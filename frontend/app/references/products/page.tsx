"use client";

import { useCallback } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { referencesApi, Product } from "@/services/api/referencesApi";

export default function ProductsPage() {
  const { allowed } = useRouteGuard({ permission: "product.read" });

  const fetcher = useCallback(() => referencesApi.getProducts({ page: 1, limit: 100 }), []);
  const { data: products, loading, error } = useApiList<Product>(fetcher);

  if (!allowed) return null;

  const columns: DataTableColumn<Product>[] = [
    { key: "code", header: "Code", accessor: (p) => <span className="font-mono text-xs">{p.code}</span> },
    { key: "name", header: "Nom", accessor: (p) => <span className="font-medium">{p.name}</span> },
    { key: "category_name", header: "Catégorie", accessor: (p) => p.category_name || "—" },
    { key: "unit_name", header: "Unité", accessor: (p) => p.unit_name || "—" },
    {
      key: "is_active",
      header: "Statut",
      accessor: (p) => <StatusBadge status={p.is_active ? "Actif" : "Inactif"} variant={p.is_active ? "success" : "secondary"} />,
    },
  ];

  return (
    <AppShell>
      <PageHeader
        title="Produits"
        description="Gestion du catalogue de produits finis"
      />
      <DataTable columns={columns} data={products} loading={loading} error={error} />
    </AppShell>
  );
}