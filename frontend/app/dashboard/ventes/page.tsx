"use client";

import { useCallback } from "react";
import Link from "next/link";
import { BadgePercent, Clock, ShoppingCart, Wallet } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { salesApi, type SalesOrder } from "@/services/api/salesApi";
import { formatCurrency } from "@/lib/format";

export default function VentesDashboardPage() {
  const { allowed } = useRouteGuard({ permission: "sales.read" });

  const fetchOrders = useCallback(
    async () => (await salesApi.getOrders({ page: 1, limit: 100 })).items as SalesOrder[],
    []
  );
  const { data: orders, loading: ordersLoading, error: ordersError } =
    useApiList<SalesOrder>(fetchOrders);

  if (!allowed) return null;

  const totalRevenue = orders.reduce((sum, o) => sum + (o.total_amount || 0), 0);
  const shippedOrders = orders.filter((o) => o.status === "delivered" || o.status === "shipped").length;
  const pendingOrders = orders.filter((o) => o.status === "draft" || o.status === "validated").length;
  const avgTicket = orders.length > 0 ? totalRevenue / orders.length : 0;
  const recentOrders = [...orders].sort((a, b) => b.id - a.id).slice(0, 5);

  return (
    <AppShell>
      <PageHeader
        title="Dashboard Ventes"
        description="Chiffre d'affaires, commandes et pipeline commercial"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Chiffre d'affaires" value={formatCurrency(totalRevenue)} subtitle={`${orders.length} commandes`} icon={<BadgePercent className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="Commandes livrées" value={shippedOrders} subtitle={`sur ${orders.length} commandes`} icon={<ShoppingCart className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="En attente" value={pendingOrders} subtitle="brouillon / validée" icon={<Clock className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="Ticket moyen" value={formatCurrency(avgTicket)} subtitle="par commande" icon={<Wallet className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-medium text-muted-foreground">Dernières commandes</h2>
          <Link href="/sales/orders" className="text-xs font-medium text-brand hover:underline">
            Voir tout
          </Link>
        </div>
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          {recentOrders.length === 0 ? (
            <p className="p-4 text-sm text-muted-foreground">Aucune commande pour le moment.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="p-3 font-medium">Référence</th>
                  <th className="p-3 font-medium">Client</th>
                  <th className="p-3 font-medium">Montant</th>
                  <th className="p-3 font-medium">Statut</th>
                </tr>
              </thead>
              <tbody>
                {recentOrders.map((o) => (
                  <tr key={o.id} className="border-b border-border last:border-0">
                    <td className="p-3 font-medium">{o.reference}</td>
                    <td className="p-3 text-muted-foreground">{o.customer_name || `Client #${o.customer_id}`}</td>
                    <td className="p-3">{formatCurrency(o.total_amount || 0)}</td>
                    <td className="p-3 text-muted-foreground">{o.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {pendingOrders > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">Alertes</h2>
          <div className="rounded-lg border border-yellow-500 bg-yellow-50/20 p-3">
            <p className="text-sm font-medium">Commandes en attente</p>
            <p className="text-xs text-muted-foreground">{pendingOrders} commandes sont en état brouillon/validée</p>
          </div>
        </div>
      )}
    </AppShell>
  );
}
