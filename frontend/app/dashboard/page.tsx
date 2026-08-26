"use client";

import { useCallback } from "react";
import Link from "next/link";
import { BadgePercent, Package, ShieldCheck, ShoppingCart, Users, Wheat } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { usePermissions } from "@/hooks/use-permission";
import { salesApi } from "@/services/api/salesApi";
import { referencesApi } from "@/services/api/referencesApi";
import { qualityApi } from "@/services/api/qualityApi";
import { formatCurrency } from "@/lib/format";

export default function DashboardPage() {
  const { allowed } = useRouteGuard();

  const fetchOrders = useCallback(
    async () => (await salesApi.getOrders({ page: 1, limit: 100 })).items,
    []
  );
  const fetchProducts = useCallback(() => referencesApi.getProducts({ page: 1, limit: 100 }), []);
  const fetchMaterials = useCallback(() => referencesApi.getRawMaterials({ page: 1, limit: 100 }), []);
  const fetchControls = useCallback(() => qualityApi.getControls({ page: 1, limit: 100 }), []);

  const { data: orders, loading: ordersLoading, error: ordersError } = useApiList(fetchOrders);
  const { data: products, loading: productsLoading, error: productsError } = useApiList(fetchProducts);
  const { data: materials, loading: materialsLoading, error: materialsError } = useApiList(fetchMaterials);
  const { data: controls, loading: controlsLoading, error: controlsError } = useApiList(fetchControls);

  if (!allowed) return null;

  const revenue = orders.reduce((sum, o) => sum + (o.total_amount || 0), 0);
  const shipped = orders.filter((o) => o.status === "delivered").length;
  const nonConforme = controls.filter((c) => c.overall_status === "NON_CONFORME").length;

  const shortcuts = [
    { label: "Produits", href: "/references/products", icon: Package, perm: "product.read" },
    { label: "Clients", href: "/sales/customers", icon: Users, perm: "sales.read" },
    { label: "Commandes", href: "/sales/orders", icon: ShoppingCart, perm: "sales.read" },
    { label: "Qualité", href: "/quality", icon: ShieldCheck, perm: "quality.read" },
  ];
  const perms = usePermissions(shortcuts.map((s) => s.perm));
  const visibleShortcuts = shortcuts.filter((s) => perms[s.perm]);

  return (
    <AppShell>
      <PageHeader
        title="Tableau de bord"
        description="Le flux du pain — matières, production, vente, trésorerie"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          title="Chiffre d'affaires"
          value={formatCurrency(revenue)}
          subtitle={`${orders.length} commandes`}
          icon={<BadgePercent className="h-5 w-5" />}
          loading={ordersLoading}
          error={ordersError !== null}
        />
        <KpiCard
          title="Commandes livrées"
          value={shipped}
          subtitle={`sur ${orders.length} commandes`}
          icon={<ShoppingCart className="h-5 w-5" />}
          loading={ordersLoading}
          error={ordersError !== null}
        />
        <KpiCard
          title="Produits"
          value={products.length}
          subtitle={`${materials.length} matières premières`}
          icon={<Wheat className="h-5 w-5" />}
          loading={productsLoading || materialsLoading}
          error={productsError !== null || materialsError !== null}
        />
        <KpiCard
          title="Non-conformités"
          value={nonConforme}
          subtitle={`${controls.length} contrôles qualité`}
          icon={<ShieldCheck className="h-5 w-5" />}
          loading={controlsLoading}
          error={controlsError !== null}
        />
      </div>

      <h2 className="mb-3 mt-8 text-sm font-medium text-muted-foreground">Raccourcis</h2>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {visibleShortcuts.map((s) => (
          <Link
            key={s.href}
            href={s.href}
            className="flex items-center gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-brand hover:bg-brand/5"
          >
            <s.icon className="h-5 w-5 text-brand" />
            <span className="text-sm font-medium text-foreground">{s.label}</span>
          </Link>
        ))}
      </div>
    </AppShell>
  );
}