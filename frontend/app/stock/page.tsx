"use client";

import { useCallback, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { stockApi, StockBatch } from "@/services/api/stockApi";
import { formatDate } from "@/lib/format";

export default function StockPage() {
  const { allowed } = useRouteGuard({ permission: "stock.read" });

  const fetcher = useCallback(() => stockApi.getBatches({ page: 1, limit: 100 }), []);
  const { data: batches, loading, error } = useApiList<StockBatch>(fetcher);

  const [tabs, setTabs] = useState<"batches" | "materials">("batches");

  if (!allowed) return null;

  const columns: DataTableColumn<StockBatch>[] = [
    { key: "reference", header: "Référence", accessor: (b) => <span className="font-mono text-xs">{b.reference}</span> },
    { key: "material_id", header: "Cible", accessor: (b) => (b.material_id ? `Matière #${b.material_id}` : `Produit #${b.product_id}`) },
    { key: "quantity", header: "Quantité", accessor: (b) => b.quantity },
    { key: "expiry_date", header: "Péremption", accessor: (b) => (b.expiry_date ? formatDate(b.expiry_date, "short") : "—") },
    {
      key: "status",
      header: "Statut",
      accessor: (b) => <StatusBadge status={b.status} />,
    },
  ];

  return (
    <AppShell>
      <PageHeader title="Stock" description="Lots, matières premières et gestion des emplacements" />
      <div className="mb-4 flex gap-1 rounded-lg border border-border bg-card p-1">
        {(["batches", "materials"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setTabs(tab)}
            className={`flex-1 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              tabs === tab ? "bg-brand text-white" : "text-muted-foreground hover:bg-muted"
            }`}
          >
            {tab === "batches" ? "Lots" : "Matières"}
          </button>
        ))}
      </div>
      {tabs === "batches" && <DataTable columns={columns} data={batches} loading={loading} error={error} />}
      {tabs === "materials" && <MaterialsTab />}
    </AppShell>
  );
}

function MaterialsTab() {
  const fetcher = useCallback(() => stockApi.getMaterials(), []);
  const { data: materials, loading, error } = useApiList(fetcher);

  const columns: DataTableColumn<{ id: number; reference: string; label: string; quantity: number }>[] = [
    { key: "reference", header: "Référence", accessor: (m) => <span className="font-mono text-xs">{m.reference}</span> },
    { key: "label", header: "Matière", accessor: (m) => <span className="font-medium">{m.label}</span> },
    { key: "quantity", header: "Solde", accessor: (m) => m.quantity },
  ];

  return <DataTable columns={columns} data={materials} loading={loading} error={error} />;
}