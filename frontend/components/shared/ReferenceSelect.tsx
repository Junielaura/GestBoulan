"use client";

import React from "react";

import { apiFetch } from "@/lib/http";
import { cn } from "@/lib/utils";

interface ReferenceItem {
  id: number | string;
  label?: string;
  code?: string;
  is_active?: boolean;
}

const SOURCE_MAP: Record<string, string> = {
  units: "/units",
  "product-categories": "/product-categories",
  "raw-material-categories": "/raw-material-categories",
};

interface ReferenceSelectProps {
  source: "units" | "product-categories" | "raw-material-categories";
  value: number | string | null;
  onChange: (value: number | string | null) => void;
  placeholder?: string;
  /** Inclure aussi les entités archivées (édition d'une fiche archivée) */
  includeInactive?: boolean;
  required?: boolean;
}

/**
 * Select alimenté par un référentiel. Par défaut, n'expose que les entités
 * actives ; `includeInactive` ajoute les archivées (marquées) pour l'édition.
 */
export function ReferenceSelect({
  source,
  value,
  onChange,
  placeholder = "— Sélectionner —",
  includeInactive = false,
  required = false,
}: ReferenceSelectProps) {
  const [items, setItems] = React.useState<ReferenceItem[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let cancelled = false;
    const fetchItems = async () => {
      const url = SOURCE_MAP[source];
      if (!url) return;
      const res = await apiFetch<{ items: ReferenceItem[] }>(`${url}?limit=100`);
      if (cancelled) return;
      if (res.success && res.data) {
        setItems(res.data.items);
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
