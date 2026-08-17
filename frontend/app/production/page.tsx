"use client";

import { useCallback } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { productionApi, ProductionOrder } from "@/services/api/productionApi";
import { formatDate } from "@/lib/format";

export default function ProductionPage() {
  const { allowed } = useRouteGuard({ permission: "production.read" });

  const fetcher = useCallback(() => productionApi.getOrders({ page: 1, limit: 100 }), []);
  const { data: orders, loading, error } = useApiList<ProductionOrder>(fetcher);

  if (!allowed) return null;

  const columns: DataTableColumn<ProductionOrder>[] = [
    { key: "reference", header: "Référence", accessor: (o) => <span className="font-mono text-xs">{o.reference}</span> },
    { key: "product_id", header: "Produit", accessor: (o) => o.product_label || `#${o.product_id}` },
    { key: "qty_prevue", header: "Prévu", accessor: (o) => o.qty_prevue },
    { key: "qty_produite", header: "Produit", accessor: (o) => o.qty_produite },
    { key: "date_planifiee", header: "Planifié", accessor: (o) => (o.date_planifiee ? formatDate(o.date_planifiee, "short") : "—") },
    {
      key: "status",
      header: "Statut",
      accessor: (o) => <StatusBadge status={o.status} />,
    },
  ];

  return (
    <AppShell>
      <PageHeader title="Production" description="Ordres de fabrication et planning" />
      <DataTable columns={columns} data={orders} loading={loading} error={error} />
    </AppShell>
  );
}