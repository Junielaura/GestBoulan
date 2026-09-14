"use client";

import React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BadgePercent,
  ChevronDown,
  ChefHat,
  ClipboardList,
  Factory,
  FileText,
  Landmark,
  LayoutDashboard,
  LogOut,
  Package,
  Settings,
  ShieldCheck,
  ShoppingCart,
  Truck,
  UserRound,
  Warehouse,
  Wheat,
} from "lucide-react";
import { useAuth } from "@/store/authStore";
import { BrandMark } from "@/components/brand/BrandMark";
import { cn } from "@/lib/utils";

interface SubItemDef {
  label: string;
  href: string;
  permission: string;
}

interface NavItemDef {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  permission: string;
  submenu?: SubItemDef[];
}

const NAV_ITEMS: NavItemDef[] = [
  {
    label: "Tableau de bord",
    href: "/dashboard",
    icon: LayoutDashboard,
    permission: "dashboard.read",
    submenu: [
      { label: "Vue globale", href: "/dashboard", permission: "dashboard.read" },
      { label: "Ventes", href: "/dashboard/ventes", permission: "sales.read" },
      { label: "Comptabilité", href: "/dashboard/comptabilite", permission: "accounting.read" },
      { label: "Production", href: "/dashboard/production", permission: "production.read" },
    ],
  },
  {
    label: "Référentiels",
    href: "/references/products",
    icon: Package,
    permission: "product.read",
    submenu: [
      { label: "Produits", href: "/references/products", permission: "product.read" },
      { label: "Matières premières", href: "/references/raw-materials", permission: "raw_material.read" },
      { label: "Catégories produits", href: "/references/product-categories", permission: "product_category.read" },
      { label: "Catégories matières", href: "/references/raw-material-categories", permission: "raw_material_category.read" },
      { label: "Unités", href: "/references/units", permission: "unit.read" },
    ],
  },
  { label: "Achats", href: "/purchases", icon: ShoppingCart, permission: "purchase.read" },
  { label: "Stock", href: "/stock", icon: Warehouse, permission: "stock.read" },
  { label: "Recettes", href: "/recipes", icon: ChefHat, permission: "recipe.read" },
  { label: "Production", href: "/production", icon: Factory, permission: "production.read" },
  { label: "Traçabilité", href: "/traceability", icon: ClipboardList, permission: "traceability.read" },
  { label: "Qualité", href: "/quality", icon: ShieldCheck, permission: "quality.read" },
  { label: "Ventes", href: "/sales/orders", icon: BadgePercent, permission: "sales.read", submenu: [
    { label: "Commandes", href: "/sales/orders", permission: "sales.read" },
    { label: "Livraisons", href: "/deliveries", permission: "delivery.read" },
  ]},
  { label: "Facturation", href: "/billing", icon: FileText, permission: "invoice.read", submenu: [
    { label: "Factures", href: "/billing", permission: "invoice.read" },
    { label: "Paiements", href: "/billing/payments", permission: "payment.read" },
    { label: "Factures fournisseurs", href: "/billing/supplier-invoices", permission: "invoice.read" },
  ]},
  { label: "Comptabilité", href: "/accounting", icon: Landmark, permission: "accounting.read" },
  { label: "Profil", href: "/account", icon: UserRound, permission: "dashboard.read" },
  { label: "Paramètres", href: "/settings", icon: Settings, permission: "settings.update" },
];

export const Sidebar: React.FC = () => {
  const { user, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  const handleLogout = async () => {
    await logout();
    router.push("/auth/login");
  };

  const [openSubmenu, setOpenSubmenu] = React.useState<string | null>(null);

  const permissions = user?.permissions || [];
  const filteredNav = NAV_ITEMS.filter((item) => permissions.includes(item.permission));

  const isActive = (href: string) => pathname === href || pathname.startsWith(`${href}/`);

  return (
    <aside className="fixed inset-y-0 left-0 z-30 flex w-64 flex-col border-r border-border bg-brand-deep text-white">
      <div className="flex items-center gap-3 border-b border-white/10 px-5 py-5">
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 ring-1 ring-white/25">
          <BrandMark className="h-5 w-5" />
        </div>
        <div>
          <span className="block font-display text-lg font-semibold tracking-tight">
            GestBoulan
          </span>
          <span className="block text-xs text-white/60">ERP · Boulangerie industrielle</span>
        </div>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-4">
        {filteredNav.map((item) => {
          const sub = item.submenu?.filter((s) => permissions.includes(s.permission));          const hasSub = !!sub?.length;
          const open = openSubmenu === item.href;
          return (
            <div key={item.href}>
              <Link
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                  isActive(item.href) && !hasSub
                    ? "bg-white/15 text-white"
                    : "text-white/70 hover:bg-white/10 hover:text-white"
                )}
                onClick={() => {
                  if (hasSub) {
                    setOpenSubmenu(open ? null : item.href);
                  }
                }}
              >
                <item.icon className="h-[18px] w-[18px] shrink-0" />
                <span className="flex-1">{item.label}</span>
                {hasSub && (
                  <ChevronDown
                    className={cn(
                      "h-4 w-4 transition-transform text-white/60",
                      open && "rotate-180"
                    )}
                  />
                )}
              </Link>
              {hasSub && open && (
                <div className="pl-6 pt-1">
                  {sub!.map((s) => (
                    <Link
                      key={s.href}
                      href={s.href}
                      className={cn(
                        "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                        isActive(s.href)
                          ? "bg-white/15 text-white"
                          : "text-white/70 hover:bg-white/10 hover:text-white"
                      )}
                    >
                      <span className="w-1.5 h-1.5 rounded-full bg-white/30" />
                      <span>{s.label}</span>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-4">
        <div className="mb-3 flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-harvest text-white">
            <Wheat className="h-4 w-4" />
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-white">
              {user?.full_name || user?.username || "Utilisateur"}
            </p>
            <p className="truncate text-xs text-white/60">{user?.roles?.[0] || ""}</p>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/15 px-3 py-2 text-sm text-white/80 transition-colors hover:bg-white/10 hover:text-white"
        >
          <LogOut className="h-4 w-4" />
          Se déconnecter
        </button>
      </div>
    </aside>
  );
};