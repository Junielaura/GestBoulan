"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface Supplier {
  [key: string]: unknown;

  id: number;
  reference: string;
  label: string;
  email: string;
  phone: string;
  address: string;
  city: string;
  postal_code: string;
  country: string;
  is_active: boolean;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
}

export const suppliersConfig: CrudResourceConfig<Supplier> = {
  resource: "suppliers",
  tag: "Supplier",
  title: "Fournisseurs",
  description: "Référentiel des fournisseurs",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "reference", header: "Référence", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "email", header: "Email" },
    { key: "phone", header: "Téléphone" },
    { key: "city", header: "Ville" },
    { key: "is_active", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouveau fournisseur",
    edit: "Modifier le fournisseur",
    archive: "Archiver le fournisseur",
    reactivate: "Réactiver le fournisseur",
  },
  perms: {
    read: "supplier.read",
    create: "supplier.create",
    update: "supplier.update",
    archive: "supplier.delete",
  },
  searchPlaceholder: "Rechercher un fournisseur…",
  schema: {
    create: {
      defaultValues: () => ({
        reference: "",
        label: "",
        email: "",
        phone: "",
        address: "",
        city: "",
        postal_code: "",
        country: "France",
      }),
      fields: [
        { name: "reference", label: "Référence", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "email", label: "Email", kind: "text", placeholder: "contact@fournisseur.com" },
        { name: "phone", label: "Téléphone", kind: "text", placeholder: "+33 1 23 45 67 89" },
        { name: "address", label: "Adresse", kind: "textarea" },
        { name: "city", label: "Ville", kind: "text" },
        { name: "postal_code", label: "Code postal", kind: "text", placeholder: "75001" },
        { name: "country", label: "Pays", kind: "text" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Supplier,
      fields: [
        { name: "reference", label: "Référence", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "email", label: "Email", kind: "text" },
        { name: "phone", label: "Téléphone", kind: "text" },
        { name: "address", label: "Adresse", kind: "textarea" },
        { name: "city", label: "Ville", kind: "text" },
        { name: "postal_code", label: "Code postal", kind: "text" },
        { name: "country", label: "Pays", kind: "text" },
      ],
    },
  },
  rowClick: true,
};

export interface PurchaseOrder {
  [key: string]: unknown;

  id: number;
  reference: string;
  supplier_id: number;
  supplier_label?: string;
  order_date: string;
  status: string;
  total_amount: number;
  comment: string | null;
  items: PurchaseOrderItem[];
  created_at: string;
  updated_at: string;
}

export interface PurchaseOrderItem {
  [key: string]: unknown;

  id: number;
  raw_material_id: number;
  raw_material_label?: string;
  quantity: number;
  unit_price: number;
}

export const purchaseOrdersConfig: CrudResourceConfig<PurchaseOrder> = {
  resource: "purchase-orders",
  tag: "PurchaseOrder",
  title: "Commandes fournisseurs",
  description: "Gestion des commandes fournisseurs",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "supplier_label", header: "Fournisseur", accessor: (o) => o.supplier_label ?? "—" },
    { key: "order_date", header: "Date", accessor: (o) => o.order_date ? o.order_date.split("T")[0] : "—" },
    { key: "status", header: "Statut", type: "status" },
    { key: "total_amount", header: "Total TTC", type: "currency" },
  ],
  labels: {
    create: "Nouvelle commande",
    edit: "Modifier la commande",
    archive: "Annuler la commande",
    reactivate: "Réactiver la commande",
  },
  perms: {
    read: "purchase.read",
    create: "purchase.create",
    update: "purchase.update",
    archive: "purchase.cancel",
  },
  searchPlaceholder: "Rechercher une commande…",
  document: {
    lineLabel: "Ligne",
    lineFields: [
      { name: "raw_material_id", label: "Matière première", kind: "select", required: true, reference: { source: "raw-materials", labelKey: "label", valueKey: "id" } },
      { name: "quantity", label: "Quantité", kind: "number", required: true, min: 1 },
      { name: "unit_price", label: "Prix unitaire", kind: "currency", required: true, min: 0 },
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
        supplier_id: null,
        order_date: new Date().toISOString().split("T")[0],
        comment: "",
        items: [],
      }),
      fields: [
        { name: "supplier_id", label: "Fournisseur", kind: "select", required: true, reference: { source: "suppliers", labelKey: "label", valueKey: "id" } },
        { name: "order_date", label: "Date commande", kind: "date", required: true },
        { name: "comment", label: "Commentaire", kind: "textarea" },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as PurchaseOrder,
      fields: [
        { name: "supplier_id", label: "Fournisseur", kind: "select", required: true, reference: { source: "suppliers", labelKey: "label", valueKey: "id" } },
        { name: "order_date", label: "Date commande", kind: "date", required: true },
        { name: "comment", label: "Commentaire", kind: "textarea" },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
  },
  workflowActions: [
    { action: "send", label: "Envoyer", kind: "default", perm: "purchase.send", visible: (row) => row.status === "draft", confirm: { title: "Envoyer la commande", description: "Confirmer l'envoi au fournisseur ?", confirmText: "Envoyer" } },
    { action: "cancel", label: "Annuler", kind: "destructive", perm: "purchase.cancel", visible: (row) => row.status === "draft", confirm: { title: "Annuler la commande", description: "Cette action est irréversible.", confirmText: "Annuler", destructive: true } },
  ],
};

export interface GoodsReceipt {
  [key: string]: unknown;

  id: number;
  reference: string;
  purchase_order_id: number;
  status: string;
  delivered_at: string;
  comment: string | null;
  items: GoodsReceiptItem[];
}

export interface GoodsReceiptItem {
  [key: string]: unknown;

  id: number;
  goods_receipt_id: number;
  purchase_order_item_id: number;
  quantity_received: number;
  condition: string;
}

export const goodsReceiptsConfig: CrudResourceConfig<GoodsReceipt> = {
  resource: "goods-receipts",
  tag: "GoodsReceipt",
  title: "Réceptions",
  description: "Gestion des réceptions fournisseurs",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 3h6M9 9h6M5 9a2 2 0 012-2h6a2 2 0 012 2v6a2 2 0 01-2 2H7a2 2 0 00-2 2v6a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-1a2 2 0 00-2 2v1h-2V7a4 4 0 00-4-4H5a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "Référence", className: "font-mono text-xs" },
    { key: "purchase_order_id", header: "Commande N°", accessor: (o) => `#${o.purchase_order_id}` },
    { key: "delivered_at", header: "Date réception", accessor: (o) => o.delivered_at ? o.delivered_at.split("T")[0] : "—" },
    { key: "items", header: "Lignes", accessor: (o) => o.items?.length ?? 0 },
  ],
  labels: {
    create: "Nouvelle réception",
    edit: "Modifier la réception",
    archive: "Archiver la réception",
    reactivate: "Réactiver la réception",
  },
  perms: {
    read: "receipt.read",
    create: "receipt.create",
    update: "receipt.update",
    archive: "receipt.archive",
  },
  searchPlaceholder: "Rechercher une réception…",
  document: {
    lineLabel: "Ligne",
    lineFields: [
      { name: "quantity_received", label: "Quantité reçue", kind: "number", required: true, min: 1 },
      { name: "condition", label: "État", kind: "select", options: [
        { label: "OK", value: "ok" },
        { label: "Endommagé", value: "damaged" },
        { label: "Partiellement endommagé", value: "partially_damaged" },
        { label: "Non conforme", value: "non_conform" },
      ]},
    ],
    getLines: (values) => (values.items as Record<string, unknown>[]) ?? [],
    setLines: (values, lines) => { values.items = lines; },
  },
  schema: {
    create: {
      defaultValues: () => ({
        reference: "",
        purchase_order_id: null,
        items: [],
        comment: "",
      }),
      fields: [
        { name: "purchase_order_id", label: "Commande", kind: "select", required: true, reference: { source: "purchase-orders", labelKey: "reference", valueKey: "id" } },
        { name: "comment", label: "Commentaire", kind: "textarea" },
        { name: "items", label: "Lignes reçues", kind: "lines", required: true },
      ],
    },
    update: {
      getValues: (row) => row as unknown as GoodsReceipt,
      fields: [
        { name: "comment", label: "Commentaire", kind: "textarea" },
      ],
    },
  },
};