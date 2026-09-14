"use client";

import { useCallback } from "react";
import Link from "next/link";
import { Calendar, Clock, Package } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { productionApi, type ProductionOrder } from "@/services/api/productionApi";
import { formatCurrency } from "@/lib/format";

export default function ProductionDashboardPage() {
  const { allowed } = useRouteGuard({ permission: "production.read" });

  const fetchProductionOrders = useCallback(
    async () => (await productionApi.getOrders({ page: 1, limit: 100 })).items as ProductionOrder[],
    []
  );
  const { data: productionOrders, loading, error } =
    useApiList<ProductionOrder>(fetchProductionOrders);

  if (!allowed) return null;

  const total = productionOrders.length;
  const inProduction = productionOrders.filter((o) => o.status === "en_production").length;
  const planned = productionOrders.filter((o) => o.status === "planifie" || o.status === "valide").length;
  const annualBudget = productionOrders.reduce((sum, o) => sum + (o.qty_prevue || 0), 0);
  const ongoing = [...productionOrders]
    .filter((o) => o.status === "en_production" || o.status === "planifie" || o.status === "valide")
    .sort((a, b) => b.id - a.id)
    .slice(0, 5);

  return (
    <AppShell>
      <PageHeader
        title="Dashboard Production"
        description="Ordres de fabrication, avancement et quantités prévues"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Ordres fabrication" value={total} subtitle="total" icon={<Calendar className="h-5 w-5" />} loading={loading} error={error !== null} />
        <KpiCard title="En production" value={inProduction} subtitle={`sur ${total}`} icon={<Clock className="h-5 w-5" />} loading={loading} error={error !== null} />
        <KpiCard title="Planifié" value={planned} subtitle={`sur ${total}`} icon={<Package className="h-5 w-5" />} loading={loading} error={error !== null} />
        <KpiCard title="Budget annuel" value={formatCurrency(annualBudget)} subtitle="qté prévue" icon={<Package className="h-5 w-5" />} loading={loading} error={error !== null} />
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-medium text-muted-foreground">OF en cours</h2>
          <Link href="/production" className="text-xs font-medium text-brand hover:underline">
            Voir tout
          </Link>
        </div>
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          {ongoing.length === 0 ? (
            <p className="p-4 text-sm text-muted-foreground">Aucun ordre de fabrication en cours.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="p-3 font-medium">Référence</th>
                  <th className="p-3 font-medium">Produit</th>
                  <th className="p-3 font-medium">Qté prévue</th>
                  <th className="p-3 font-medium">Statut</th>
                </tr>
              </thead>
              <tbody>
                {ongoing.map((o) => (
                  <tr key={o.id} className="border-b border-border last:border-0">
                    <td className="p-3 font-medium">{o.reference}</td>
                    <td className="p-3 text-muted-foreground">{o.product_label || `Produit #${o.product_id}`}</td>
                    <td className="p-3">{o.qty_prevue}</td>
                    <td className="p-3 text-muted-foreground">{o.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {inProduction > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">Alertes</h2>
          <div className="rounded-lg border border-blue-500 bg-blue-50/20 p-3">
            <p className="text-sm font-medium">En production</p>
            <p className="text-xs text-muted-foreground">{inProduction} ordres de fabrication en cours</p>
          </div>
        </div>
      )}
    </AppShell>
  );
}
