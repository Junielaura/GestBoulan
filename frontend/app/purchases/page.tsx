"use client";

import { useCallback, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { purchasingApi, PurchaseOrder } from "@/services/api/purchasingApi";

export default function PurchasesPage() {
  const { allowed } = useRouteGuard({ permission: "purchase.read" });

  const fetcher = useCallback(() => purchasingApi.getOrders({ page: 1, limit: 100 }), []);
  const { data: orders, loading, error } = useApiList<PurchaseOrder>(fetcher);

  const [tabs, setTabs] = useState<"orders" | "suppliers">("orders");

  if (!allowed) return null;

  const columns: DataTableColumn<PurchaseOrder>[] = [
    { key: "reference", header: "Référence", accessor: (o) => <span className="font-mono text-xs">{o.reference}</span> },
    { key: "supplier_name", header: "Fournisseur", accessor: (o) => o.supplier_name || `#${o.supplier_id}` },
    {
      key: "status",
      header: "Statut",
      accessor: (o) => <StatusBadge status={o.status} />,
    },
    { key: "delivered_qty", header: "Qté reçue", accessor: (o) => o.delivered_qty },
  ];

  return (
    <AppShell>
      <PageHeader
        title="Achats"
        description="Gestion des commandes fournisseurs et réceptions"
      />
      <div className="mb-4 flex gap-1 rounded-lg border border-border bg-card p-1">
        {(["orders", "suppliers"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setTabs(tab)}
            className={`flex-1 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              tabs === tab ? "bg-brand text-white" : "text-muted-foreground hover:bg-muted"
            }`}
          >
            {tab === "orders" ? "Commandes" : "Fournisseurs"}
          </button>
        ))}
      </div>
      {tabs === "orders" && (
        <DataTable columns={columns} data={orders} loading={loading} error={error} />
      )}
      {tabs === "suppliers" && <SuppliersTab />}
    </AppShell>
  );
}

function SuppliersTab() {
  const fetcher = useCallback(() => purchasingApi.getSuppliers({ page: 1, limit: 100 }), []);
  const { data: suppliers, loading, error } = useApiList(fetcher);

  const columns: DataTableColumn<{ id: number; name: string; email: string | null; phone: string | null; is_active: boolean }>[] = [
    { key: "name", header: "Nom", accessor: (s) => <span className="font-medium">{s.name}</span> },
    { key: "email", header: "Email", accessor: (s) => s.email || "—" },
    { key: "phone", header: "Téléphone", accessor: (s) => s.phone || "—" },
    {
      key: "is_active",
      header: "Statut",
      accessor: (s) => <StatusBadge status={s.is_active ? "Actif" : "Inactif"} variant={s.is_active ? "success" : "secondary"} />,
    },
  ];

  return <DataTable columns={columns} data={suppliers} loading={loading} error={error} />;
}