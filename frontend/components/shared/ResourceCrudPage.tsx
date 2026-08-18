"use client";

import React from "react";

import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, DataTableColumn, DataTableRowAction } from "@/components/shared/DataTable";
import { FilterBar } from "@/components/shared/FilterBar";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { FormDialog, FormDialogState } from "@/components/shared/FormDialog";
import { DetailPanel } from "@/components/shared/DetailPanel";
import { ExportButton } from "@/components/shared/ExportButton";
import { Button } from "@/components/ui/button";
import { usePermission } from "@/hooks/use-permission";
import { createCrudApi } from "@/services/crud/crudApi";
import { CrudResourceConfig } from "@/services/crud/types";
import { isConflictError } from "@/lib/error";

interface ResourceCrudPageProps<T> {
  config: CrudResourceConfig<T>;
}

const PAGE_SIZE = 20;

/**
 * Orchestrateur CRUD : à partir d'une config de module, rend la page complète
 * (liste + recherche + filtres + pagination + création/édition en modale +
 * archivage/réactivation + export CSV + détail avec historique d'audit).
 */
export function ResourceCrudPage<T extends { id: number | string; is_active?: boolean }>({
  config,
}: ResourceCrudPageProps<T>) {
  const api = React.useMemo(
    () => createCrudApi<T>({ tag: config.tag, baseUrl: config.resource }),
    [config.tag, config.resource]
  );

  const [page, setPage] = React.useState(1);
  const [search, setSearch] = React.useState("");
  const [debouncedSearch, setDebouncedSearch] = React.useState("");

  React.useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(t);
  }, [search]);

  const { data, isLoading, isError, error, refetch } = api.useListQuery({
    page,
    limit: PAGE_SIZE,
    search: debouncedSearch || undefined,
  });

  const [formState, setFormState] = React.useState<FormDialogState<T>>({ open: false, mode: "create" });
  const [confirmState, setConfirmState] = React.useState<{
    open: boolean;
    mode: "archive" | "reactivate";
    row?: T;
  }>({ open: false, mode: "archive" });
  const [detailState, setDetailState] = React.useState<{ open: boolean; row?: T }>({ open: false });

  const [createMutation, { isLoading: creating }] = api.useCreateMutation();
  const [updateMutation, { isLoading: updating }] = api.useUpdateMutation();
  const [archiveMutation] = api.useArchiveMutation();
  const [reactivateMutation] = api.useReactivateMutation();
  const [mutationError, setMutationError] = React.useState<string | null>(null);

  const canCreate = usePermission(config.perms.create);
  const canUpdate = usePermission(config.perms.update);
  const canArchive = usePermission(config.perms.archive);

  const openCreate = () => {
    setMutationError(null);
    setFormState({ open: true, mode: "create" });
  };

  const openEdit = (row: T) => {
    setMutationError(null);
    setFormState({ open: true, mode: "edit", row });
  };

  const handleSubmit = async (values: Record<string, unknown>) => {
    setMutationError(null);
    try {
      if (formState.mode === "create") {
        await createMutation(values as never).unwrap();
      } else if (formState.row) {
        const row = formState.row;
        await updateMutation({ id: row.id, body: { ...values, version: (row as { version?: number }).version ?? 1 } as never }).unwrap();
      }
      setFormState({ open: false, mode: "create" });
    } catch (err) {
      if (isConflictError(err)) {
        setMutationError("Cette fiche a été modifiée par un autre utilisateur. Les données viennent d'être rechargées.");
        refetch();
        setFormState({ open: false, mode: "create" });
        setDetailState({ open: false });
      } else {
        setMutationError(err instanceof Error ? err.message : "Erreur lors de l'enregistrement");
      }
      throw err;
    }
  };

  const requestArchive = (row: T) => {
    setConfirmState({ open: true, mode: "archive", row });
  };

  const requestReactivate = (row: T) => {
    setConfirmState({ open: true, mode: "reactivate", row });
  };

  const handleConfirm = async () => {
    const row = confirmState.row;
    if (!row) return;
    try {
      if (confirmState.mode === "archive") {
        await archiveMutation(row.id).unwrap();
      } else {
        await reactivateMutation(row.id).unwrap();
      }
      setConfirmState({ open: false, mode: "archive" });
    } catch (err) {
      setMutationError(err instanceof Error ? err.message : "Erreur lors de l'opération");
    }
  };

  const extraActions: DataTableRowAction<T>[] = [];

  if (canUpdate) {
    extraActions.push({ label: "Modifier", onClick: openEdit });
  }
  if (canArchive) {
    for (const action of config.extraActions ?? []) {
      extraActions.push({ label: action.label, kind: action.kind, onClick: action.onClick });
    }
    extraActions.push({
      label: "Archiver",
      kind: "destructive",
      onClick: requestArchive,
      visible: (row) => row.is_active !== false,
    });
    extraActions.push({
      label: "Réactiver",
      onClick: requestReactivate,
      visible: (row) => row.is_active === false,
    });
  }

  const columns: DataTableColumn<T>[] = config.columns;

  const openDetail = (row: T) => setDetailState({ open: true, row });
  const rowClick = config.rowClick ? openDetail : undefined;

  const exportColumns = columns.map((c) => ({ header: c.header, key: c.key }));
  const exportRows = (data?.items ?? []).map((row) => {
    const out: Record<string, unknown> = {};
    for (const col of columns) {
      out[col.key] = (row as Record<string, unknown>)[col.key];
    }
    return out;
  });

  const detailFields = config.detailPanel
    ? []
    : config.columns.map((col) => ({
        label: col.header,
        value: (detailState.row as Record<string, unknown> | undefined)?.[col.key] as React.ReactNode,
      }));

  return (
    <AppShell>
      <PageHeader
        title={config.title}
        description={config.description}
        icon={config.icon}
        actions={
          <>
            {canCreate && (
              <Button type="button" onClick={openCreate}>
                {config.labels.create}
              </Button>
            )}
            <ExportButton
              filename={`${config.resource}-${new Date().toISOString().slice(0, 10)}.csv`}
              columns={exportColumns}
              data={exportRows}
              disabled={!data || data.items.length === 0}
            />
          </>
        }
      />

      <FilterBar
        search={search}
        onSearchChange={(v) => {
          setSearch(v);
          setPage(1);
        }}
        searchPlaceholder={config.searchPlaceholder ?? "Rechercher…"}
        onClearFilters={() => {
          setSearch("");
          setPage(1);
        }}
      />

      {mutationError && (
        <div role="alert" className="mb-4 rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
          {mutationError}
        </div>
      )}

      <DataTable<T>
        columns={columns}
        data={data?.items ?? []}
        loading={isLoading}
        error={isError ? (error as string) ?? "Erreur de chargement" : null}
        emptyMessage={`Aucun ${config.title.toLowerCase()}.`}
        page={page}
        total={data?.total}
        limit={PAGE_SIZE}
        onPageChange={setPage}
        rowKey={(r) => r.id}
        onRowClick={rowClick}
        rowActions={extraActions}
      />

      <FormDialog<T>
        key={
          formState.open
            ? `${formState.mode}-${formState.row ? String((formState.row as { id: number | string }).id) : "new"}`
            : "closed"
        }
        state={formState}
        title={formState.mode === "create" ? config.labels.create : config.labels.edit}
        fields={formState.mode === "create" ? config.schema.create.fields : config.schema.update.fields}
        initialValues={
          formState.mode === "create"
            ? config.schema.create.defaultValues() as unknown as Record<string, unknown>
            : config.schema.update.getValues(formState.row) as Record<string, unknown>
        }
        onClose={() => setFormState({ open: false, mode: "create" })}
        onSubmit={handleSubmit}
        submitting={creating || updating}
        error={mutationError}
      />

      <ConfirmDialog
        isOpen={confirmState.open}
        onConfirm={handleConfirm}
        onCancel={() => setConfirmState({ open: false, mode: "archive" })}
        title={confirmState.mode === "archive" ? config.labels.archive : config.labels.reactivate}
        description={
          confirmState.mode === "archive"
            ? config.labels.confirmArchive ?? "Cette action archive la fiche. Elle restera consultable."
            : config.labels.confirmReactivate ?? "Cette action réactive la fiche."
        }
        confirmText={confirmState.mode === "archive" ? "Archiver" : "Réactiver"}
        destructive={confirmState.mode === "archive"}
      />

      {config.rowClick && detailState.row && (
        <DetailPanel
          open={detailState.open}
          onClose={() => setDetailState({ open: false })}
          title={config.labels.detail ?? config.title}
          module={config.resource}
          entityId={detailState.row.id}
          fields={
            config.detailPanel
              ? [{ label: "Fiche", value: config.detailPanel(detailState.row) }]
              : detailFields
          }
        />
      )}
    </AppShell>
  );
}
