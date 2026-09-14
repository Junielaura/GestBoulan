"use client";

import { useCallback } from "react";
import Link from "next/link";
import { BadgePercent, Package, ShieldCheck, ShoppingCart, Folder, Clock, FileWarning, Users as UsersIcon, Wallet, Calendar, Landmark } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { usePermissions } from "@/hooks/use-permission";
import { salesApi } from "@/services/api/salesApi";
import { productionApi } from "@/services/api/productionApi";
import { billingApi } from "@/services/api/billingApi";
import { formatCurrency } from "@/lib/format";
import type { SalesOrder } from "@/services/api/salesApi";
import type { Invoice } from "@/services/api/billingApi";
import type { ProductionOrder } from "@/services/api/productionApi";

interface LettrageStats {
  total_lettrage: number;
  payed_invoices: number;
  pending_lettrage: number;
  total_unpaid: number;
}

export default function DashboardPage() {
  const { allowed } = useRouteGuard();

  const fetchOrders = useCallback(
    async () => (await salesApi.getOrders({ page: 1, limit: 100 })).items as SalesOrder[],
    []
  );
  const fetchInvoices = useCallback(
    async () => (await billingApi.getInvoices({ page: 1, limit: 50 })).items,
    []
  );
  const fetchProductionOrders = useCallback(
    async () => (await productionApi.getOrders({ page: 1, limit: 50 })).items,
    []
  );
  const fetchLettrageStats = useCallback(async () => {
    const res = await billingApi.getLettrageStats({ page: 1, limit: 1 });
    const stats = (res as unknown as { items?: LettrageStats[] }).items?.[0];
    return [stats ?? { total_lettrage: 0, payed_invoices: 0, pending_lettrage: 0, total_unpaid: 0 }];
  }, []);

  const {
    data: orders,
    loading: ordersLoading,
    error: ordersError,
  } = useApiList<SalesOrder>(fetchOrders);
  const {
    data: invoices,
    loading: invoicesLoading,
    error: invoicesError,
  } = useApiList<Invoice>(fetchInvoices);
  const {
    data: productionOrders,
    loading: productionOrdersLoading,
    error: productionOrdersError,
  } = useApiList<ProductionOrder>(fetchProductionOrders);
  const {
    data: lettrage,
  } = useApiList<LettrageStats>(fetchLettrageStats);

  const alertIconColors = { danger: "text-red-500", warning: "text-yellow-500", info: "text-blue-500" } as const;

  // Synthèse globale : 4 chiffres clés
  const totalRevenue = orders.reduce((sum, o) => sum + (o.total_amount || 0), 0);
  const pendingOrders = orders.filter((o) => o.status === "draft" || o.status === "validated").length;
  const overdueInvoices = invoices.filter(
    (inv) => inv.due_date && new Date(inv.due_date) < new Date() && inv.status !== "paid"
  ).length;
  const inProduction = productionOrders.filter((o) => o.status === "en_production").length;

  // Lettrage en attente (alertes uniquement)
  const pendingLettrage = lettrage?.[0]?.pending_lettrage || 0;

  // Alertes
  const alerts: { type: "danger" | "warning" | "info"; title: string; count: number; description: string }[] = [];

  if (overdueInvoices > 0) {
    alerts.push({
      type: "danger",
      title: "Factures en retard",
      count: overdueInvoices,
      description: `${overdueInvoices} factures sont en retard de paiement`,
    });
  }
  if (pendingOrders > 0) {
    alerts.push({
      type: "warning",
      title: "Commandes en attente",
      count: pendingOrders,
      description: `${pendingOrders} commandes sont en état brouillon/valide`,
    });
  }
  if (inProduction > 0) {
    alerts.push({
      type: "info",
      title: "En production",
      count: inProduction,
      description: `${inProduction} production en cours`,
    });
  }
  if (pendingLettrage > 0) {
    alerts.push({
      type: "warning",
      title: "Lettrage en attente",
      count: pendingLettrage,
      description: `${pendingLettrage} paiements en attente de lettrage`,
    });
  }

  const shortcuts = [
    { label: "Produits", href: "/references/products", icon: Package, perm: "product.read" },
    { label: "Clients", href: "/sales/customers", icon: UsersIcon, perm: "sales.read" },
    { label: "Commandes", href: "/sales/orders", icon: ShoppingCart, perm: "sales.read" },
    { label: "Livraisons", href: "/deliveries", icon: Folder, perm: "delivery.read" },
    { label: "Qualité", href: "/quality", icon: ShieldCheck, perm: "quality.read" },
    { label: "Comptabilité", href: "/accounting", icon: Landmark, perm: "accounting.read" },
    { label: "Planning", href: "/production", icon: Calendar, perm: "production.read" },
    { label: "Lettrage", href: "/billing/payments", icon: Wallet, perm: "payment.read" },
  ];
  const perms = usePermissions(shortcuts.map((s) => s.perm));
  const visibleShortcuts = shortcuts.filter((s) => perms[s.perm]);

  if (!allowed) return null;

  return (
    <AppShell>
      <PageHeader
        title="Tableau de bord"
        description="Le flux du pain — matières, production, vente, trésorerie"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Chiffre d'affaires" value={formatCurrency(totalRevenue)} subtitle={`${orders.length} commandes`} icon={<BadgePercent className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="Commandes en attente" value={pendingOrders} subtitle="brouillon / validée" icon={<Clock className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="Factures en retard" value={overdueInvoices} subtitle="impayées" icon={<FileWarning className="h-5 w-5" />} loading={invoicesLoading} error={invoicesError !== null} />
        <KpiCard title="En production" value={inProduction} subtitle={`sur ${productionOrders.length} OF`} icon={<Clock className="h-5 w-5" />} loading={productionOrdersLoading} error={productionOrdersError !== null} />
      </div>

      <div className="mt-6">
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">Dashboards par module</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {perms["sales.read"] && (
          <Link href="/dashboard/ventes" className="flex items-center gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-brand hover:bg-brand/5">
            <ShoppingCart className="h-5 w-5 text-brand" />
            <span>
              <span className="block text-sm font-medium text-foreground">Dashboard Ventes</span>
              <span className="block text-xs text-muted-foreground">CA, commandes, pipeline</span>
            </span>
          </Link>
          )}
          {perms["accounting.read"] && (
          <Link href="/dashboard/comptabilite" className="flex items-center gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-brand hover:bg-brand/5">
            <Folder className="h-5 w-5 text-brand" />
            <span>
              <span className="block text-sm font-medium text-foreground">Dashboard Comptabilité</span>
              <span className="block text-xs text-muted-foreground">TVA, impayés, lettrage</span>
            </span>
          </Link>
          )}
          {perms["production.read"] && (
          <Link href="/dashboard/production" className="flex items-center gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-brand hover:bg-brand/5">
            <Package className="h-5 w-5 text-brand" />
            <span>
              <span className="block text-sm font-medium text-foreground">Dashboard Production</span>
              <span className="block text-xs text-muted-foreground">OF, avancement, quantités</span>
            </span>
          </Link>
          )}
        </div>
      </div>

      <div className="mt-6">
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">Alertes</h2>
        {alerts.length === 0 ? (
          <p className="text-sm text-muted-foreground">Aucune alerte.</p>
        ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          {alerts.map((alert) => (
            <div
              key={alert.title}
              className={`p-3 rounded-lg border ${
                alert.type === "danger" ? "border-red-500 bg-red-50/20" :
                alert.type === "warning" ? "border-yellow-500 bg-yellow-50/20" :
                "border-blue-500 bg-blue-50/20"
              }`}
            >
              <div className="flex items-start gap-2">
                <BadgePercent className={`h-4 w-4 ${alertIconColors[alert.type]} shrink-0`} />
                <div className="flex-1">
                  <p className="font-medium text-sm">{alert.title}</p>
                  <p className="text-xs text-muted-foreground">{alert.description}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
        )}
      </div>

      <h2 className="mb-3 mt-8 text-sm font-medium text-muted-foreground">Raccourcis</h2>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        {visibleShortcuts.map((s) => (
          <Link
            key={s.href}
            href={s.href}
            className="flex items-center gap-2 rounded-lg border border-border bg-card p-2 transition-colors hover:border-brand hover:bg-brand/5"
          >
            <s.icon className="h-4 w-4 text-brand" />
            <span className="text-xs font-medium text-foreground">{s.label}</span>
          </Link>
        ))}
      </div>
    </AppShell>
  );
}
