"use client";

import React from "react";

import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, DataTableColumn, DataTableRowAction } from "@/components/shared/DataTable";
import { FilterBar } from "@/components/shared/FilterBar";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { FormDialog } from "@/components/shared/FormDialog";
import { DocumentFormDialog } from "@/components/shared/DocumentFormDialog";
import { DetailPanel } from "@/components/shared/DetailPanel";
import { ExportButton } from "@/components/shared/ExportButton";
import { Button } from "@/components/ui/button";
import { usePermission, usePermissions } from "@/hooks/use-permission";
import { createCrudApi } from "@/services/crud/crudApi";
import { CrudResourceConfig, WorkflowAction, ChildCreateAction, FormDialogState } from "@/services/crud/types";
import { extractApiError, isConflictError } from "@/lib/error";

interface ResourceCrudPageProps<T> {
  config: CrudResourceConfig<T>;
}

const PAGE_SIZE = 20;

/**
 * Orchestrateur CRUD : à partir d'une config de module, rend la page complète
 * (liste + recherche + filtres + pagination + création/édition en modale +
 * archivage/réactivation + export CSV + détail avec historique d'audit).
 * Nouvelles capacités : mode document (DocumentFormDialog), placement bouton "table",
 * embedded (sans AppShell), workflowActions, childCreateActions, archiveable/editable.
 */
export function ResourceCrudPage<T extends { id: number | string; is_active?: boolean; version?: number }>({
  config,
}: ResourceCrudPageProps<T>) {
  const api = React.useMemo(
    () => createCrudApi<T>({ tag: config.tag, baseUrl: config.resource, listAdapter: config.listAdapter }),
    [config.tag, config.resource, config.listAdapter]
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
    mode: "archive" | "reactivate" | "workflow";
    action?: WorkflowAction<T>;
    row?: T;
  }>({ open: false, mode: "archive" });
  const [detailState, setDetailState] = React.useState<{ open: boolean; row?: T }>({ open: false });
  const [childActionState, setChildActionState] = React.useState<{
    open: boolean;
    action: { action: ChildCreateAction<T>; row: T; defaultValues: Record<string, unknown> } | null;
  }>({ open: false, action: null });

  const [createMutation, { isLoading: creating }] = api.useCreateMutation();
  const [updateMutation, { isLoading: updating }] = api.useUpdateMutation();
  const [archiveMutation] = api.useArchiveMutation();
  const [reactivateMutation] = api.useReactivateMutation();
  const actionMutation = api.useActionMutation?.();
  const childCreateMutation = api.useCreateChildMutation?.();
  const [mutationError, setMutationError] = React.useState<string | null>(null);

  const canCreate = usePermission(config.perms.create);
  const canUpdate = usePermission(config.perms.update);
  const canArchive = usePermission(config.perms.archive);

  const allPermKeys = [
    ...(config.workflowActions?.filter((wf) => wf.perm).map((wf) => wf.perm!) ?? []),
    ...(config.childCreateActions?.filter((cc) => cc.perm).map((cc) => cc.perm!) ?? []),
  ];
  const permMap = usePermissions(allPermKeys);

  const workflowPerms = config.workflowActions?.map((wf) => (!wf.perm ? true : permMap[wf.perm!])) ?? [];
  const childPerms = config.childCreateActions?.map((cc) => (!cc.perm ? true : permMap[cc.perm!])) ?? [];

  const isDocumentMode = !!config.document;
  const headerFields = isDocumentMode
    ? config.schema.create.fields.filter((f) => f.kind !== "lines")
    : config.schema.create.fields;

  // Mappe la ressource CRUD vers le module d'audit du backend (noms irréguliers).
  const AUDIT_MODULE_BY_RESOURCE: Record<string, string> = {
    "accounting/accounts": "accounting",
    "accounting/fiscal-years": "accounting",
    "accounting/accounting-periods": "accounting",
    "accounting/journal-entries": "accounting",
    "billing/invoices": "invoices",
    "billing/credit-notes": "credit-notes",
    "sales/customers": "customers",
    "sales/orders": "sales-orders",
    "production/orders": "production",
    "production/work-centers": "production",
    "stock/adjustments": "stock",
    "stock/inventories": "stock",
    "stock/locations": "stock",
    "quality/controls": "quality",
    "quality/criteria": "quality",
  };
  const auditModule =
    config.auditModule ?? AUDIT_MODULE_BY_RESOURCE[config.resource] ?? config.resource;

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
      let payload = values;
      if (isDocumentMode && config.document) {
        payload = { ...values };
      }
      if (formState.mode === "create") {
        await createMutation(payload as never).unwrap();
      } else if (formState.row) {
        const row = formState.row;
        await updateMutation({ id: row.id, body: { ...payload, version: (row as { version?: number }).version ?? 1 } as never }).unwrap();
      }
      setFormState({ open: false, mode: "create" });
    } catch (err) {
      if (isConflictError(err)) {
        setMutationError("Cette fiche a été modifiée par un autre utilisateur. Les données viennent d'être rechargées.");
        refetch();
        setFormState({ open: false, mode: "create" });
        setDetailState({ open: false });
      } else {
        setMutationError(extractApiError(err));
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

  const requestWorkflow = (action: WorkflowAction<T>, row: T) => {
    setConfirmState({ open: true, mode: "workflow", action, row });
  };

  const handleConfirm = async () => {
    const row = confirmState.row;
    if (!row) return;
    try {
      if (confirmState.mode === "archive") {
        await archiveMutation(row.id).unwrap();
      } else if (confirmState.mode === "reactivate") {
        await reactivateMutation(row.id).unwrap();
      } else if (confirmState.mode === "workflow" && confirmState.action) {
        const trigger = actionMutation?.[0];
        if (!trigger) throw new Error("useActionMutation non disponible");
        await trigger({ id: row.id, action: confirmState.action.action, body: {} } as never).unwrap();
      }
      setConfirmState({ open: false, mode: "archive" });
    } catch (err) {
      setMutationError(extractApiError(err));
    }
  };

  const openChildAction = (action: ChildCreateAction<T>, row: T) => {
    const defaultValues = action.defaultValues(row);
    setChildActionState({
      open: true,
      action: { action, row, defaultValues },
    });
  };

  const handleChildSubmit = async (values: Record<string, unknown>) => {
    if (!childActionState.action || !childCreateMutation) return;
    const { action, row: childRow } = childActionState.action;
    try {
      const [trigger] = childCreateMutation;
      await trigger({ id: childRow.id, path: action.path, body: values } as never).unwrap();
      setChildActionState({ open: false, action: null });
    } catch (err) {
      setMutationError(extractApiError(err));
    }
  };

  const openDetail = (row: T) => setDetailState({ open: true, row });
  const rowClick = config.rowClick ? openDetail : undefined;

  const extraActions: DataTableRowAction<T>[] = [];

  extraActions.push({ label: "Détails", onClick: openDetail });

  if (canUpdate && config.editable !== false) {
    extraActions.push({ label: "Modifier", onClick: openEdit });
  }

  if (config.workflowActions) {
    config.workflowActions.forEach((wf, i) => {
      if (!workflowPerms[i]) return;
      extraActions.push({
        label: wf.label,
        kind: wf.kind ?? "default",
        visible: wf.visible,
        confirm: wf.confirm,
        onClick: (row) => requestWorkflow(wf, row),
      });
    });
  }

  if (config.childCreateActions) {
    config.childCreateActions.forEach((cc, i) => {
      if (!childPerms[i]) return;
      extraActions.push({
        label: cc.label,
        kind: cc.kind ?? "default",
        visible: cc.visible,
        onClick: (row) => openChildAction(cc, row),
      });
    });
  }

  if (canArchive && config.archiveable !== false) {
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

  const isEmbedded = config.embedded ?? false;

  const renderPageHeader = () => (
    <PageHeader
      title={config.title}
      description={config.description}
      icon={config.icon}
      actions={
        <>
          {canCreate && <Button type="button" onClick={openCreate}>{config.labels.create}</Button>}
          <ExportButton
            filename={`${config.resource}-${new Date().toISOString().slice(0, 10)}.csv`}
            columns={exportColumns}
            data={exportRows}
            disabled={!data || data.items.length === 0}
          />
        </>
      }
    />
  );

  const renderTableArea = () => (
    <>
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
        rowActions={extraActions.length > 0 ? extraActions : undefined}
      />
    </>
  );

  const renderDialog = () => {
    if (!formState.open) return null;

    if (isDocumentMode && config.document) {
      return (
        <DocumentFormDialog<T>
          key={`${formState.mode}-${formState.row ? String((formState.row as { id: number | string }).id) : "new"}`}
          state={formState}
          title={formState.mode === "create" ? config.labels.create : config.labels.edit}
          headerFields={headerFields}
          initialValues={
            formState.mode === "create"
              ? config.schema.create.defaultValues() as unknown as Record<string, unknown>
              : config.schema.update.getValues(formState.row) as Record<string, unknown>
          }
          document={config.document}
          onClose={() => setFormState({ open: false, mode: "create" })}
          onSubmit={handleSubmit}
          submitting={creating || updating}
          error={mutationError}
        />
      );
    }

    return (
      <FormDialog<T>
        key={
          formState.open
            ? `${formState.mode}-${formState.row ? String((formState.row as { id: number | string }).id) : "new"}`
            : "closed"
        }
        state={formState}
        title={formState.mode === "create" ? config.labels.create : config.labels.edit}
        fields={headerFields}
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
    );
  };

  const renderConfirmDialog = () => {
    if (!confirmState.open) return null;
    let title = "";
    let description = "";
    let confirmText = "";
    let destructive = false;
    if (confirmState.mode === "archive") {
      title = config.labels.archive;
      description = config.labels.confirmArchive ?? "Cette action archive la fiche. Elle restera consultable.";
      confirmText = "Archiver";
      destructive = true;
    } else if (confirmState.mode === "reactivate") {
      title = config.labels.reactivate;
      description = config.labels.confirmReactivate ?? "Cette action réactive la fiche.";
      confirmText = "Réactiver";
    } else if (confirmState.mode === "workflow" && confirmState.action) {
      title = confirmState.action.confirm?.title ?? confirmState.action.label;
      description = confirmState.action.confirm?.description ?? `Confirmer l'action ${confirmState.action.label} ?`;
      confirmText = confirmState.action.confirm?.confirmText ?? "Confirmer";
      destructive = confirmState.action.confirm?.destructive ?? confirmState.action.kind === "destructive";
    }
    return (
      <ConfirmDialog
        isOpen={confirmState.open}
        onConfirm={handleConfirm}
        onCancel={() => setConfirmState({ open: false, mode: "archive" })}
        title={title}
        description={description}
        confirmText={confirmText}
        destructive={destructive}
      />
    );
  };

  const content = (
    <>
      {renderPageHeader()}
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
      {renderTableArea()}
      {renderDialog()}
      {childActionState.open && childActionState.action && (
        <FormDialog<T>
          key={`child-${childActionState.action.action.path}-${String(childActionState.action.row.id)}`}
          state={{ open: true, mode: "create" }}
          title={childActionState.action.action.dialogTitle}
          fields={childActionState.action.action.fields}
          initialValues={childActionState.action.defaultValues}
          onClose={() => setChildActionState({ open: false, action: null })}
          onSubmit={handleChildSubmit}
          submitting={childCreateMutation?.[1]?.isLoading}
        />
      )}
      {renderConfirmDialog()}
      {detailState.open && detailState.row && (
        <DetailPanel
          open={detailState.open}
          onClose={() => setDetailState({ open: false })}
          title={config.labels.detail ?? config.title}
          module={auditModule}
          entityId={detailState.row.id}
          fields={
            config.detailPanel
              ? [{ label: "Fiche", value: config.detailPanel(detailState.row) }]
              : detailFields
          }
        />
      )}
    </>
  );

  if (isEmbedded) {
    return <>{content}</>;
  }

  return <AppShell>{content}</AppShell>;
}