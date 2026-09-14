// Table route -> permission requise (source : Sidebar.tsx + useRouteGuard).
// Le préfixe le plus long gagne, donc les sous-dashboards prennent le pas sur /dashboard.
import type { Permission } from "@/lib/rbac";
export const ROUTE_PERMISSIONS: ReadonlyArray<{ prefix: string; permission: Permission }> = [
  { prefix: "/dashboard/ventes", permission: "sales.read" },
  { prefix: "/dashboard/comptabilite", permission: "accounting.read" },
  { prefix: "/dashboard/production", permission: "production.read" },
  { prefix: "/dashboard", permission: "dashboard.read" },
  { prefix: "/references/products", permission: "product.read" },
  { prefix: "/references/raw-materials", permission: "raw_material.read" },
  { prefix: "/references/product-categories", permission: "product_category.read" },
  { prefix: "/references/raw-material-categories", permission: "raw_material_category.read" },
  { prefix: "/references/units", permission: "unit.read" },
  { prefix: "/purchases", permission: "purchase.read" },
  { prefix: "/stock", permission: "stock.read" },
  { prefix: "/recipes", permission: "recipe.read" },
  { prefix: "/production", permission: "production.read" },
  { prefix: "/traceability", permission: "traceability.read" },
  { prefix: "/quality", permission: "quality.read" },
  { prefix: "/sales", permission: "sales.read" },
  { prefix: "/deliveries", permission: "delivery.read" },
  { prefix: "/billing", permission: "invoice.read" },
  { prefix: "/accounting", permission: "accounting.read" },
  { prefix: "/settings", permission: "settings.update" },
  { prefix: "/account", permission: "dashboard.read" },
];

export function permissionForPath(pathname: string): Permission | null {
  let best: { prefix: string; permission: Permission } | null = null;
  for (const entry of ROUTE_PERMISSIONS) {
    if (pathname === entry.prefix || pathname.startsWith(`${entry.prefix}/`)) {
      if (!best || entry.prefix.length > best.prefix.length) best = entry;
    }
  }
  return best ? best.permission : null;
}
