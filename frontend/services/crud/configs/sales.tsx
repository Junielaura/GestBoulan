"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface Customer {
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

export const customersConfig: CrudResourceConfig<Customer> = {
  resource: "sales/customers",
  tag: "Customer",
  title: "Clients",
  description: "Référentiel des clients",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" /></svg>,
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
    create: "Nouveau client",
    edit: "Modifier le client",
    archive: "Archiver le client",
    reactivate: "Réactiver le client",
  },
  perms: {
    read: "customer.read",
    create: "customer.create",
    update: "customer.update",
    archive: "customer.delete",
  },
  searchPlaceholder: "Rechercher un client…",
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
        { name: "email", label: "Email", kind: "text", placeholder: "contact@client.com" },
        { name: "phone", label: "Téléphone", kind: "text", placeholder: "+33 1 23 45 67 89" },
        { name: "address", label: "Adresse", kind: "textarea" },
        { name: "city", label: "Ville", kind: "text" },
        { name: "postal_code", label: "Code postal", kind: "text", placeholder: "75001" },
        { name: "country", label: "Pays", kind: "text" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Customer,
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
  workflowActions: [
    { action: "reactivate", label: "Réactiver", kind: "default", perm: "customer.reactivate" },
  ],
};

export interface SalesOrder {
  [key: string]: unknown;

  id: number;
  reference: string;
  customer_id: number;
  customer_label?: string;
  order_date: string;
  status: string;
  total_amount: number;
  items: SalesOrderItem[];
  created_at: string;
  updated_at: string;
}

export interface SalesOrderItem {
  [key: string]: unknown;

  id: number;
  product_id: number;
  product_label?: string;
  quantity: number;
  unit_price: number;
}

export const salesOrdersConfig: CrudResourceConfig<SalesOrder> = {
  resource: "sales/orders",
  tag: "SalesOrder",
  title: "Commandes clients",
  description: "Gestion des commandes clients",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "customer_label", header: "Client", accessor: (o) => o.customer_label ?? "—" },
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
    read: "sales.read",
    create: "sales.create",
    update: "sales.update",
    archive: "sales.cancel",
  },
  searchPlaceholder: "Rechercher une commande…",
  document: {
    lineLabel: "Ligne",
    lineFields: [
      { name: "product_id", label: "Produit", kind: "select", required: true, reference: { source: "products", labelKey: "label", valueKey: "id" } },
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
        customer_id: null,
        order_date: new Date().toISOString().split("T")[0],
        items: [],
      }),
      fields: [
        { name: "customer_id", label: "Client", kind: "select", required: true, reference: { source: "customers", labelKey: "label", valueKey: "id" } },
        { name: "order_date", label: "Date commande", kind: "date", required: true },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as SalesOrder,
      fields: [
        { name: "customer_id", label: "Client", kind: "select", required: true, reference: { source: "customers", labelKey: "label", valueKey: "id" } },
        { name: "order_date", label: "Date commande", kind: "date", required: true },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
  },
  workflowActions: [
    { action: "validate", label: "Valider", kind: "default", perm: "sales.validate", visible: (row) => row.status === "draft", confirm: { title: "Valider la commande", description: "Confirmer la validation ?", confirmText: "Valider" } },
    { action: "reserve", label: "Réserver stock", kind: "default", perm: "sales.reserve", visible: (row) => row.status === "validated", confirm: { title: "Réserver le stock", description: "Réserver les articles ?", confirmText: "Réserver" } },
    { action: "prepare", label: "Préparer", kind: "default", perm: "sales.prepare", visible: (row) => row.status === "reserved", confirm: { title: "Préparer la commande", description: "Passer en préparation ?", confirmText: "Préparer" } },
    { action: "ready", label: "Prête à expédier", kind: "default", perm: "sales.ready", visible: (row) => row.status === "preparing", confirm: { title: "Marquer prête", description: "La commande est prête ?", confirmText: "Prête" } },
    { action: "ship", label: "Expédier", kind: "default", perm: "sales.ship", visible: (row) => row.status === "ready", confirm: { title: "Expédier", description: "Confirmer l'expédition ?", confirmText: "Expédier" } },
    { action: "cancel", label: "Annuler", kind: "destructive", perm: "sales.cancel", visible: (row) => ["draft", "validated", "reserved", "preparing", "ready"].includes(row.status), confirm: { title: "Annuler", description: "Annuler la commande ?", confirmText: "Annuler", destructive: true } },
  ],
};

export interface Delivery {
  [key: string]: unknown;

  id: number;
  reference: string;
  sales_order_id: number;
  customer_id: number;
  status: string;
  delivery_date: string;
  items?: DeliveryItem[];
}

export interface DeliveryItem {
  [key: string]: unknown;

  id: number;
  delivery_id: number;
  quantity: number;
  condition: string;
}

export const deliveriesConfig: CrudResourceConfig<Delivery> = {
  resource: "sales/deliveries",
  tag: "Delivery",
  title: "Livraisons",
  description: "Gestion des livraisons clients",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2 10l8 8 12-12M5 15l-2 2" /></svg>,
  actionsPlacement: "table",
  archiveable: false,
  editable: false,
  columns: [
    { key: "reference", header: "Référence", className: "font-mono text-xs" },
    { key: "sales_order_id", header: "Commande N°" },
    { key: "customer_id", header: "Client N°" },
    { key: "delivery_date", header: "Date livraison", accessor: (o) => o.delivery_date ? o.delivery_date.split("T")[0] : "—" },
    { key: "items", header: "Lignes", accessor: (o) => o.items?.length ?? 0 },
  ],
  labels: {
    create: "Nouvelle livraison",
    edit: "Modifier la livraison",
    archive: "Archiver la livraison",
    reactivate: "Réactiver la livraison",
  },
  perms: {
    read: "delivery.read",
    create: "delivery.create",
    update: "delivery.update",
    archive: "delivery.cancel",
  },
  searchPlaceholder: "Rechercher une livraison…",
  schema: {
    create: {
      defaultValues: () => ({
        reference: "",
        sales_order_id: null,
        customer_id: null,
        items: [],
      }),
      fields: [
        { name: "sales_order_id", label: "Commande", kind: "number", required: true },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Delivery,
      fields: [],
    },
  },
  workflowActions: [
    { action: "prepare", label: "Préparer", kind: "default", perm: "delivery.prepare", visible: (row) => row.status === "reserved", confirm: { title: "Préparer la livraison", description: "Préparer cette livraison ?", confirmText: "Préparer" } },
    { action: "ship", label: "Expédier", kind: "default", perm: "delivery.ship", visible: (row) => row.status === "preparing", confirm: { title: "Expédier", description: "Confirmer l'expédition ?", confirmText: "Expédier" } },
    { action: "cancel", label: "Annuler", kind: "destructive", perm: "delivery.cancel", visible: (row) => ["scheduled", "preparation", "reserved"].includes(row.status as string), confirm: { title: "Annuler", description: "Annuler cette livraison ?", confirmText: "Annuler", destructive: true } },
  ],
};