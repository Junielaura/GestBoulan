"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface StockLocation {
  [key: string]: unknown;

  id: number;
  code: string;
  label: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export const stockLocationsConfig: CrudResourceConfig<StockLocation> = {
  resource: "stock/locations",
  tag: "StockLocation",
  title: "Emplacements",
  description: "Emplacements de stockage",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 15a4 4 0 004 4h9a5 5 0 10-.1-9.999 5.002 5.002 0 10-9.78 2.096A4.001 4.001 0 003 15z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "description", header: "Description" },
    { key: "is_active", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouvel emplacement",
    edit: "Modifier l'emplacement",
    archive: "Archiver l'emplacement",
    reactivate: "Réactiver l'emplacement",
  },
  perms: {
    read: "stock.read",
    create: "stock.location",
    update: "stock.location",
    archive: "stock.location",
  },
  searchPlaceholder: "Rechercher un emplacement…",
  schema: {
    create: {
      defaultValues: () => ({
        code: "",
        label: "",
        description: "",
      }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as StockLocation,
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
  },
  archiveable: false,
  editable: true,
};

export interface StockAdjustment {
  [key: string]: unknown;

  id: number;
  reference: string;
  location_id: number;
  location_label?: string;
  adjustment_date: string;
  status: string;
  items: StockAdjustmentItem[];
  created_at: string;
  updated_at: string;
}

export interface StockAdjustmentItem {
  [key: string]: unknown;

  id: number;
  raw_material_id: number;
  raw_material_label?: string;
  location_id: number;
  quantity: number;
  unit_price: number;
}

export const stockAdjustmentsConfig: CrudResourceConfig<StockAdjustment> = {
  resource: "stock/adjustments",
  tag: "StockAdjustment",
  title: "Ajustements",
  description: "Ajustements de stock",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "location_label", header: "Emplacement", accessor: (a) => a.location_label ?? "—" },
    { key: "adjustment_date", header: "Date", accessor: (a) => a.adjustment_date ? a.adjustment_date.split("T")[0] : "—" },
    { key: "status", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouvel ajustement",
    edit: "Modifier l'ajustement",
    archive: "Annuler l'ajustement",
    reactivate: "Réactiver l'ajustement",
  },
  perms: {
    read: "stock.read",
    create: "stock.adjust",
    update: "stock.adjust",
    archive: "stock.adjust",
  },
  searchPlaceholder: "Rechercher un ajustement…",
  document: {
    lineLabel: "Ligne",
    lineFields: [
      { name: "raw_material_id", label: "Matière première", kind: "select", required: true, reference: { source: "raw-materials", labelKey: "label", valueKey: "id" } },
      { name: "location_id", label: "Emplacement", kind: "select", required: true, reference: { source: "stock/locations", labelKey: "label", valueKey: "id" } },
      { name: "quantity", label: "Quantité", kind: "number", required: true },
      { name: "unit_price", label: "Prix unitaire", kind: "currency", min: 0 },
    ],
    getLines: (values) => (values.items as Record<string, unknown>[]) ?? [],
    setLines: (values, lines) => { values.items = lines; },
    computeTotals: (lines) => [
      { label: "Total HT", value: lines.reduce((sum, l) => sum + (l.unit_price as number) * (l.quantity as number), 0) },
    ],
  },
  schema: {
    create: {
      defaultValues: () => ({
        location_id: null,
        adjustment_date: new Date().toISOString().split("T")[0],
        items: [],
      }),
      fields: [
        { name: "location_id", label: "Emplacement", kind: "select", required: true, reference: { source: "stock/locations", labelKey: "label", valueKey: "id" } },
        { name: "adjustment_date", label: "Date", kind: "date", required: true },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as StockAdjustment,
      fields: [
        { name: "location_id", label: "Emplacement", kind: "select", required: true, reference: { source: "stock/locations", labelKey: "label", valueKey: "id" } },
        { name: "adjustment_date", label: "Date", kind: "date", required: true },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
  },
  workflowActions: [
    { action: "validate", label: "Valider", kind: "default", perm: "stock.adjust", visible: (row) => row.status === "draft", confirm: { title: "Valider l'ajustement", description: "Confirmer la validation ?", confirmText: "Valider" } },
    { action: "cancel", label: "Annuler", kind: "destructive", perm: "stock.adjust", visible: (row) => row.status === "draft", confirm: { title: "Annuler", description: "Annuler l'ajustement ?", confirmText: "Annuler", destructive: true } },
  ],
  archiveable: false,
};

export interface Inventory {
  [key: string]: unknown;

  id: number;
  reference: string;
  location_id: number;
  location_label?: string;
  inventory_date: string;
  status: string;
  items: InventoryItem[];
  created_at: string;
  updated_at: string;
}

export interface InventoryItem {
  [key: string]: unknown;

  id: number;
  raw_material_id: number;
  raw_material_label?: string;
  expected_quantity: number;
  counted_quantity: number;
  variance: number;
}

export const inventoriesConfig: CrudResourceConfig<Inventory> = {
  resource: "stock/inventories",
  tag: "Inventory",
  title: "Inventaires",
  description: "Inventaires de stock",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "location_label", header: "Emplacement", accessor: (i) => i.location_label ?? "—" },
    { key: "inventory_date", header: "Date", accessor: (i) => i.inventory_date ? i.inventory_date.split("T")[0] : "—" },
    { key: "status", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouvel inventaire",
    edit: "Modifier l'inventaire",
    archive: "Archiver l'inventaire",
    reactivate: "Réactiver l'inventaire",
  },
  perms: {
    read: "stock.read",
    create: "stock.inventory",
    update: "stock.inventory",
    archive: "stock.inventory",
  },
  searchPlaceholder: "Rechercher un inventaire…",
  document: {
    lineLabel: "Ligne",
    lineFields: [
      { name: "raw_material_id", label: "Matière première", kind: "select", required: true, reference: { source: "raw-materials", labelKey: "label", valueKey: "id" } },
      { name: "expected_quantity", label: "Qté théorique", kind: "number", required: true },
      { name: "counted_quantity", label: "Qté comptée", kind: "number", required: true },
      { name: "variance", label: "Écart", kind: "number" },
    ],
    getLines: (values) => (values.items as Record<string, unknown>[]) ?? [],
    setLines: (values, lines) => { values.items = lines; },
    computeTotals: (lines) => [
      { label: "Écart total", value: lines.reduce((sum, l) => sum + (l.variance as number), 0) },
    ],
  },
  schema: {
    create: {
      defaultValues: () => ({
        location_id: null,
        inventory_date: new Date().toISOString().split("T")[0],
        items: [],
      }),
      fields: [
        { name: "location_id", label: "Emplacement", kind: "select", required: true, reference: { source: "stock/locations", labelKey: "label", valueKey: "id" } },
        { name: "inventory_date", label: "Date inventaire", kind: "date", required: true },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Inventory,
      fields: [
        { name: "location_id", label: "Emplacement", kind: "select", required: true, reference: { source: "stock/locations", labelKey: "label", valueKey: "id" } },
        { name: "inventory_date", label: "Date inventaire", kind: "date", required: true },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
  },
  workflowActions: [
    { action: "complete", label: "Compléter", kind: "default", perm: "stock.inventory", visible: (row) => row.status === "draft", confirm: { title: "Compléter l'inventaire", description: "Marquer l'inventaire comme terminé ?", confirmText: "Compléter" } },
    { action: "validate", label: "Valider", kind: "default", perm: "stock.inventory", visible: (row) => row.status === "complete", confirm: { title: "Valider l'inventaire", description: "Valider les écarts ?", confirmText: "Valider" } },
  ],
  archiveable: false,
};