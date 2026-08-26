"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface PaymentMethod {
  [key: string]: unknown;

  id: number;
  code: string;
  label: string;
  type: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export const paymentMethodsConfig: CrudResourceConfig<PaymentMethod> = {
  resource: "billing/methods",
  tag: "PaymentMethod",
  title: "Moyens de paiement",
  description: "Moyens de paiement",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18a7 7 0 000-14h-18a7 7 0 000 14z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "type", header: "Type" },
    { key: "is_active", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouveau moyen",
    edit: "Modifier le moyen",
    archive: "Archiver le moyen",
    reactivate: "Réactiver le moyen",
  },
  perms: {
    read: "payment.read",
    create: "payment.create",
    update: "payment.update",
    archive: "payment.delete",
  },
  searchPlaceholder: "Rechercher un moyen…",
  schema: {
    create: {
      defaultValues: () => ({
        code: "",
        label: "",
        type: "cash",
      }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "type", label: "Type", kind: "select", required: true, options: [
          { value: "cash", label: "Espèces" },
          { value: "card", label: "Carte" },
          { value: "check", label: "Chèque" },
          { value: "transfer", label: "Virement" },
          { value: "other", label: "Autre" },
        ] },
      ],
    },
    update: {
      getValues: (row) => row as unknown as PaymentMethod,
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "type", label: "Type", kind: "select", required: true, options: [
          { value: "cash", label: "Espèces" },
          { value: "card", label: "Carte" },
          { value: "check", label: "Chèque" },
          { value: "transfer", label: "Virement" },
          { value: "other", label: "Autre" },
        ] },
      ],
    },
  },
  rowClick: true,
};

export interface Invoice {
  [key: string]: unknown;

  id: number;
  reference: string;
  invoice_type: string;
  supplier_id: number | null;
  customer_id: number | null;
  supplier_label?: string;
  customer_label?: string;
  issue_date: string | null;
  due_date: string | null;
  status: string;
  total_amount: number;
  items: InvoiceItem[];
  created_at: string;
  updated_at: string;
}

export interface InvoiceItem {
  [key: string]: unknown;

  id: number;
  description: string;
  quantity: number;
  unit_price: number;
  tax_rate: number;
  tax_amount: number;
  total: number;
}

export const invoicesConfig: CrudResourceConfig<Invoice> = {
  resource: "billing/invoices",
  tag: "Invoice",
  title: "Factures",
  description: "Gestion des factures",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "invoice_type", header: "Type" },
    { key: "supplier_label", header: "Fournisseur", accessor: (i) => i.supplier_label ?? i.customer_label ?? "—" },
    { key: "issue_date", header: "Date", accessor: (i) => i.issue_date ? i.issue_date.split("T")[0] : "—" },
    { key: "status", header: "Statut", type: "status" },
    { key: "total_amount", header: "Total TTC", type: "currency" },
  ],
  labels: {
    create: "Nouvelle facture",
    edit: "Modifier la facture",
    archive: "Annuler la facture",
    reactivate: "Réactiver la facture",
  },
  perms: {
    read: "invoice.read",
    create: "invoice.create",
    update: "invoice.update",
    archive: "invoice.cancel",
  },
  searchPlaceholder: "Rechercher une facture…",
  document: {
    lineLabel: "Ligne",
    lineFields: [
      { name: "description", label: "Description", kind: "text", required: true },
      { name: "quantity", label: "Quantité", kind: "number", required: true, min: 1 },
      { name: "unit_price", label: "Prix unitaire", kind: "currency", required: true, min: 0 },
      { name: "tax_rate", label: "TVA %", kind: "number", min: 0, max: 100, step: 0.1 },
    ],
    getLines: (values) => (values.items as Record<string, unknown>[]) ?? [],
    setLines: (values, lines) => { values.items = lines; },
    computeTotals: (lines) => [
      { label: "Total HT", value: lines.reduce((sum, l) => sum + (l.unit_price as number) * (l.quantity as number), 0) },
      { label: "TVA", value: lines.reduce((sum, l) => sum + (l.tax_amount as number), 0) },
      { label: "Total TTC", value: lines.reduce((sum, l) => sum + (l.total as number), 0) },
    ],
  },
  schema: {
    create: {
      defaultValues: () => ({
        invoice_type: "fournisseur",
        supplier_id: null,
        customer_id: null,
        issue_date: new Date().toISOString().split("T")[0],
        due_date: null,
        items: [],
      }),
      fields: [
        { name: "invoice_type", label: "Type", kind: "select", required: true, options: [{ value: "fournisseur", label: "Fournisseur" }, { value: "client", label: "Client" }] },
        { name: "supplier_id", label: "Fournisseur", kind: "select", reference: { source: "suppliers", labelKey: "label", valueKey: "id" } },
        { name: "customer_id", label: "Client", kind: "select", reference: { source: "sales/customers", labelKey: "label", valueKey: "id" } },
        { name: "issue_date", label: "Date émission", kind: "date", required: true },
        { name: "due_date", label: "Date échéance", kind: "date" },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Invoice,
      fields: [
        { name: "invoice_type", label: "Type", kind: "select", required: true, options: [{ value: "fournisseur", label: "Fournisseur" }, { value: "client", label: "Client" }] },
        { name: "supplier_id", label: "Fournisseur", kind: "select", reference: { source: "suppliers", labelKey: "label", valueKey: "id" } },
        { name: "customer_id", label: "Client", kind: "select", reference: { source: "sales/customers", labelKey: "label", valueKey: "id" } },
        { name: "issue_date", label: "Date émission", kind: "date", required: true },
        { name: "due_date", label: "Date échéance", kind: "date" },
        { name: "items", label: "Lignes", kind: "lines" },
      ],
    },
  },
  childCreateActions: [
    {
      path: "pay",
      label: "Enregistrer paiement",
      perm: "payment.create",
      dialogTitle: "Enregistrer un paiement",
      fields: [
        { name: "payment_method_id", label: "Moyen", kind: "select", required: true, reference: { source: "payment-methods", labelKey: "label", valueKey: "id" } },
        { name: "amount", label: "Montant", kind: "currency", required: true, min: 0.01 },
        { name: "payment_date", label: "Date", kind: "date", required: true },
        { name: "notes", label: "Notes", kind: "textarea" },
      ],
      defaultValues: () => ({ payment_method_id: null, amount: 0, payment_date: new Date().toISOString().split("T")[0], notes: "" }),
    },
  ],
  workflowActions: [
    { action: "issue", label: "Émettre", kind: "default", perm: "invoice.issue", visible: (row) => row.status === "brouillon", confirm: { title: "Émettre la facture", description: "Confirmer l'émission ?", confirmText: "Émettre" } },
    { action: "cancel", label: "Annuler", kind: "destructive", perm: "invoice.cancel", visible: (row) => ["brouillon", "emise", "partiellement_payee", "en_retard"].includes(row.status), confirm: { title: "Annuler la facture", description: "Annuler cette facture ?", confirmText: "Annuler", destructive: true } },
  ],
};

export interface CreditNote {
  [key: string]: unknown;

  id: number;
  reference: string;
  invoice_id: number;
  invoice_reference?: string;
  amount: number;
  reason: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export const creditNotesConfig: CrudResourceConfig<CreditNote> = {
  resource: "billing/credit-notes",
  tag: "CreditNote",
  title: "Avoirs",
  description: "Gestion des avoirs",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "invoice_reference", header: "Facture", accessor: (c) => c.invoice_reference ?? "—" },
    { key: "amount", header: "Montant", type: "currency" },
    { key: "reason", header: "Motif" },
    { key: "status", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouvel avoir",
    edit: "Modifier l'avoir",
    archive: "Archiver l'avoir",
    reactivate: "Réactiver l'avoir",
  },
  perms: {
    read: "credit_note.read",
    create: "credit_note.create",
    update: "credit_note.update",
    archive: "credit_note.delete",
  },
  searchPlaceholder: "Rechercher un avoir…",
  schema: {
    create: {
      defaultValues: () => ({
        invoice_id: null,
        amount: 0,
        reason: "",
      }),
      fields: [
        { name: "invoice_id", label: "Facture", kind: "select", required: true, reference: { source: "billing/invoices", labelKey: "reference", valueKey: "id" } },
        { name: "amount", label: "Montant", kind: "currency", required: true, min: 0.01 },
        { name: "reason", label: "Motif", kind: "textarea", required: true },
      ],
    },
    update: {
      getValues: (row) => row as unknown as CreditNote,
      fields: [
        { name: "invoice_id", label: "Facture", kind: "select", required: true, reference: { source: "billing/invoices", labelKey: "reference", valueKey: "id" } },
        { name: "amount", label: "Montant", kind: "currency", required: true, min: 0.01 },
        { name: "reason", label: "Motif", kind: "textarea", required: true },
      ],
    },
  },
};