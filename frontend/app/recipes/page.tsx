"use client";

import { useCallback } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { recipesApi, Recipe } from "@/services/api/recipesApi";

export default function RecipesPage() {
  const { allowed } = useRouteGuard({ permission: "recipe.read" });

  const fetcher = useCallback(() => recipesApi.getRecipes({ page: 1, limit: 100 }), []);
  const { data: recipes, loading, error } = useApiList<Recipe>(fetcher);

  if (!allowed) return null;

  const columns: DataTableColumn<Recipe>[] = [
    { key: "code", header: "Code", accessor: (r) => <span className="font-mono text-xs">{r.code}</span> },
    { key: "label", header: "Recette", accessor: (r) => <span className="font-medium">{r.label}</span> },
    { key: "product", header: "Produit", accessor: (r) => r.product?.label || `#${r.product_id}` },
    {
      key: "version",
      header: "Version",
      accessor: (r) => `v${r.current_version?.version ?? "—"}`,
    },
    {
      key: "status",
      header: "Statut",
      accessor: (r) => <StatusBadge status={r.current_version?.status ?? (r.is_active ? "Actif" : "Inactif")} />,
    },
  ];

  return (
    <AppShell>
      <PageHeader title="Recettes" description="Recettes de fabrication et versions" />
      <DataTable columns={columns} data={recipes} loading={loading} error={error} />
    </AppShell>
  );
}