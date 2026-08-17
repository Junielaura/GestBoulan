"use client";

import { useCallback } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { referencesApi, RawMaterial } from "@/services/api/referencesApi";

export default function RawMaterialsPage() {
  const { allowed } = useRouteGuard({ permission: "raw_material.read" });

  const fetcher = useCallback(() => referencesApi.getRawMaterials({ page: 1, limit: 100 }), []);
  const { data: materials, loading, error } = useApiList<RawMaterial>(fetcher);

  if (!allowed) return null;

  const columns: DataTableColumn<RawMaterial>[] = [
    { key: "code", header: "Code", accessor: (m) => <span className="font-mono text-xs">{m.code}</span> },
    { key: "name", header: "Nom", accessor: (m) => <span className="font-medium">{m.name}</span> },
    { key: "unit_name", header: "Unité", accessor: (m) => m.unit_name || "—" },
    {
      key: "is_active",
      header: "Statut",
      accessor: (m) => <StatusBadge status={m.is_active ? "Actif" : "Inactif"} variant={m.is_active ? "success" : "secondary"} />,
    },
  ];

  return (
    <AppShell>
      <PageHeader
        title="Matières premières"
        description="Gestion des ingrédients et matières premières"
      />
      <DataTable columns={columns} data={materials} loading={loading} error={error} />
    </AppShell>
  );
}