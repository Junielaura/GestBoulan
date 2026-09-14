"use client";

import React from "react";

import { apiFetch } from "@/lib/http";
import { cn } from "@/lib/utils";
import type { CrudReferenceSource } from "@/services/crud/types";

interface ReferenceItem {
  id: number | string;
  label?: string;
  code?: string;
  is_active?: boolean;
}

const SOURCE_MAP: Record<CrudReferenceSource, string> = {
  units: "/units",
  "product-categories": "/product-categories",
  "raw-material-categories": "/raw-material-categories",
  suppliers: "/suppliers",
  customers: "/sales/customers",
  products: "/products",
  "raw-materials": "/raw-materials",
  "work-centers": "/production/work-centers",
  "payment-methods": "/billing/methods",
  recipes: "/recipes",
  accounts: "/accounting/accounts",
  "stock/locations": "/stock/locations",
  batches: "/batches",
  "production/orders": "/production/orders",
  "quality/criteria": "/quality/criteria",
  "billing/invoices": "/billing/invoices",
  "sales/customers": "/sales/customers",
  "purchase-orders": "/purchase-orders",
  roles: "/roles",
  permissions: "/roles/permissions",
  "accounting/fiscal-years": "/accounting/fiscal-years",
  "accounting/accounting-periods": "/accounting/accounting-periods",
  "accounting/journals": "/accounting/journals",
};

interface ReferenceSelectProps {
  source: CrudReferenceSource;
  value: number | string | null;
  onChange: (value: number | string | null) => void;
  placeholder?: string;
  includeInactive?: boolean;
  required?: boolean;
  disabled?: boolean;
}

/**
 * Select alimenté par un référentiel. Par défaut, n'expose que les entités
 * actives ; `includeInactive` ajoute les archivées (marquées) pour l'édition.
 * Tolère deux formes de réponse : {success:true, items:[...]} (paginé) ou tableau brut [...] (accounts, roles).
 */
export function ReferenceSelect({
  source,
  value,
  onChange,
  placeholder = "— Sélectionner —",
  includeInactive = false,
  required = false,
  disabled = false,
}: ReferenceSelectProps) {
  const [items, setItems] = React.useState<ReferenceItem[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let cancelled = false;
    const fetchItems = async () => {
      const url = SOURCE_MAP[source];
      if (!url) return;
      const res = await apiFetch<{ items: ReferenceItem[] } | ReferenceItem[]>(`${url}?limit=100`);
      if (cancelled) return;
      if (res.success && res.data) {
        // Normaliser: réponse paginée {items} ou tableau brut
        const itemsArray = Array.isArray(res.data) ? res.data : res.data.items;
        setItems(itemsArray ?? []);
      } else {
        setError(res.error ?? "Impossible de charger la liste");
      }
      setLoading(false);
    };
    fetchItems();
    return () => {
      cancelled = true;
    };
  }, [source]);

  const activeItems = items.filter((i) => i.is_active !== false);
  const currentValue = value;
  const valueIncluded =
    currentValue !== null &&
    currentValue !== undefined &&
    (includeInactive ? items : activeItems).some((i) => String(i.id) === String(currentValue));

  if (loading) {
    return (
      <div className="h-9 w-full animate-pulse rounded-md border border-border bg-muted" />
    );
  }

  const selectClass =
    "h-9 w-full appearance-none rounded-md border border-input bg-card px-3 py-1.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-none focus:ring-1 focus:ring-ring";

  if (error) {
    return (
      <select disabled className={cn(selectClass, "text-destructive")}>
        <option>{error}</option>
      </select>
    );
  }

  const shown = includeInactive ? items : activeItems;

  return (
    <select
      value={valueIncluded ? String(currentValue) : ""}
      onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
      className={selectClass}
      required={required}
      disabled={disabled}
    >
      <option value="">{placeholder}</option>
      {shown.map((item) => (
        <option key={String(item.id)} value={String(item.id)}>
          {item.code ? `${item.code} — ` : ""}
          {item.label}
          {item.is_active === false ? " (archivé)" : ""}
        </option>
      ))}
    </select>
  );
}
