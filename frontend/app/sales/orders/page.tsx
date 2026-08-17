"use client";

import { useCallback } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { salesApi, SalesOrder } from "@/services/api/salesApi";
import { formatCurrency } from "@/lib/format";

export default function OrdersPage() {
  const { allowed } = useRouteGuard({ permission: "sales.read" });

  const fetcher = useCallback(() => salesApi.getOrders({ page: 1, limit: 100 }), []);
  const { data: orders, loading, error } = useApiList<SalesOrder>(fetcher);

  if (!allowed) return null;

  const columns: DataTableColumn<SalesOrder>[] = [
    { key: "reference", header: "Référence", accessor: (o) => <span className="font-mono text-xs">{o.reference}</span> },
    { key: "customer_name", header: "Client", accessor: (o) => o.customer_name || `#${o.customer_id}` },
    {
      key: "status",
      header: "Statut",
      accessor: (o) => <StatusBadge status={o.status} />,
    },
    { key: "total_amount", header: "Montant", accessor: (o) => formatCurrency(o.total_amount) },
    { key: "items_count", header: "Lignes", accessor: (o) => o.items.length },
  ];

  return (
    <AppShell>
      <PageHeader
        title="Commandes clients"
        description="Gestion des commandes de vente"
      />
      <DataTable columns={columns} data={orders} loading={loading} error={error} />
    </AppShell>
  );
}