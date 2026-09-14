"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface Account {
  [key: string]: unknown;

  id: number;
  code: string;
  name: string;
  account_type: string;
  description: string | null;
  is_active: boolean;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
}

export const accountsConfig: CrudResourceConfig<Account> = {
  resource: "accounting/accounts",
  tag: "Account",
  title: "Plan comptable",
  description: "Plan comptable général",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "name", header: "Libellé" },
    { key: "account_type", header: "Type" },
    { key: "is_active", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouveau compte",
    edit: "Modifier le compte",
    archive: "Archiver le compte",
    reactivate: "Réactiver le compte",
  },
  perms: {
    read: "accounting.read",
    create: "accounting.create",
    update: "accounting.update",
    archive: "accounting.delete",
  },
  searchPlaceholder: "Rechercher un compte…",
  schema: {
    create: {
      defaultValues: () => ({
        code: "",
        name: "",
        account_type: "CAPITAUX_PROPRES",
        description: "",
      }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "name", label: "Libellé", kind: "text", required: true },
        { name: "account_type", label: "Type", kind: "select", required: true, options: [
          { value: "CAPITAUX_PROPRES", label: "Capitaux propres" },
          { value: "IMMOBILISATIONS", label: "Immobilisations" },
          { value: "STOCKS", label: "Stocks" },
          { value: "TIERS", label: "Tiers" },
          { value: "TRESORERIE", label: "Trésorerie" },
          { value: "CHARGES", label: "Charges" },
          { value: "PRODUITS", label: "Produits" },
        ] },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Account,
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "name", label: "Libellé", kind: "text", required: true },
        { name: "account_type", label: "Type", kind: "select", required: true, options: [
          { value: "CAPITAUX_PROPRES", label: "Capitaux propres" },
          { value: "IMMOBILISATIONS", label: "Immobilisations" },
          { value: "STOCKS", label: "Stocks" },
          { value: "TIERS", label: "Tiers" },
          { value: "TRESORERIE", label: "Trésorerie" },
          { value: "CHARGES", label: "Charges" },
          { value: "PRODUITS", label: "Produits" },
        ] },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
  },
  listAdapter: (data: unknown) => {
    const items = data as Account[];
    return { items, total: items.length, page: 1, limit: items.length };
  },
  archiveable: false,
  editable: false,
};

export interface FiscalYear {
  [key: string]: unknown;

  id: number;
  label: string;
  start_date: string;
  end_date: string;
  is_closed: boolean;
  is_current: boolean;
  created_at: string;
  updated_at: string;
}

export const fiscalYearsConfig: CrudResourceConfig<FiscalYear> = {
  resource: "accounting/fiscal-years",
  tag: "FiscalYear",
  title: "Exercices comptables",
  description: "Exercices comptables",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "label", header: "Exercice" },
    { key: "start_date", header: "Début", accessor: (f) => f.start_date ? f.start_date.split("T")[0] : "—" },
    { key: "end_date", header: "Fin", accessor: (f) => f.end_date ? f.end_date.split("T")[0] : "—" },
    { key: "is_closed", header: "Clôturé", type: "status" },
    { key: "is_current", header: "Courant", type: "status" },
  ],
  labels: {
    create: "Nouvel exercice",
    edit: "Modifier l'exercice",
    archive: "Archiver l'exercice",
    reactivate: "Réactiver l'exercice",
  },
  perms: {
    read: "accounting.read",
    create: "accounting.create",
    update: "accounting.update",
    archive: "accounting.delete",
  },
  searchPlaceholder: "Rechercher un exercice…",
  schema: {
    create: {
      defaultValues: () => ({
        label: "",
        start_date: new Date().toISOString().split("T")[0],
        end_date: new Date(new Date().setFullYear(new Date().getFullYear() + 1)).toISOString().split("T")[0],
      }),
      fields: [
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "start_date", label: "Date début", kind: "date", required: true },
        { name: "end_date", label: "Date fin", kind: "date", required: true },
      ],
    },
    update: {
      getValues: (row) => row as unknown as FiscalYear,
      fields: [
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "start_date", label: "Date début", kind: "date", required: true },
        { name: "end_date", label: "Date fin", kind: "date", required: true },
      ],
    },
  },
  listAdapter: (data: unknown) => {
    const items = data as FiscalYear[];
    return { items, total: items.length, page: 1, limit: items.length };
  },
  archiveable: false,
  editable: false,
};

export interface AccountingPeriod {
  [key: string]: unknown;

  id: number;
  fiscal_year_id: number;
  fiscal_year_label?: string;
  label: string;
  start_date: string;
  end_date: string;
  is_closed: boolean;
  created_at: string;
  updated_at: string;
}

export const accountingPeriodsConfig: CrudResourceConfig<AccountingPeriod> = {
  resource: "accounting/accounting-periods",
  tag: "AccountingPeriod",
  title: "Périodes comptables",
  description: "Périodes comptables",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "label", header: "Période" },
    { key: "fiscal_year_label", header: "Exercice" },
    { key: "start_date", header: "Début", accessor: (p) => p.start_date ? p.start_date.split("T")[0] : "—" },
    { key: "end_date", header: "Fin", accessor: (p) => p.end_date ? p.end_date.split("T")[0] : "—" },
    { key: "is_closed", header: "Clôturée", type: "status" },
  ],
  labels: {
    create: "Nouvelle période",
    edit: "Modifier la période",
    archive: "Archiver la période",
    reactivate: "Réactiver la période",
  },
  perms: {
    read: "accounting.read",
    create: "accounting.create",
    update: "accounting.update",
    archive: "accounting.delete",
  },
  searchPlaceholder: "Rechercher une période…",
  schema: {
    create: {
      defaultValues: () => ({
        fiscal_year_id: null,
        label: "",
        start_date: new Date().toISOString().split("T")[0],
        end_date: new Date(new Date().setMonth(new Date().getMonth() + 1)).toISOString().split("T")[0],
      }),
      fields: [
        { name: "fiscal_year_id", label: "Exercice", kind: "select", required: true, reference: { source: "accounting/fiscal-years", labelKey: "label", valueKey: "id" } },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "start_date", label: "Date début", kind: "date", required: true },
        { name: "end_date", label: "Date fin", kind: "date", required: true },
      ],
    },
    update: {
      getValues: (row) => row as unknown as AccountingPeriod,
      fields: [
        { name: "fiscal_year_id", label: "Exercice", kind: "select", required: true, reference: { source: "accounting/fiscal-years", labelKey: "label", valueKey: "id" } },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "start_date", label: "Date début", kind: "date", required: true },
        { name: "end_date", label: "Date fin", kind: "date", required: true },
      ],
    },
  },
  listAdapter: (data: unknown) => {
    const items = data as AccountingPeriod[];
    return { items, total: items.length, page: 1, limit: items.length };
  },
  workflowActions: [
    { action: "close", label: "Clôturer", kind: "default", perm: "accounting.close_period", visible: (row) => !row.is_closed, confirm: { title: "Clôturer la période", description: "Confirmer la clôture ?", confirmText: "Clôturer" } },
  ],
  archiveable: false,
};

export interface JournalEntry {
  [key: string]: unknown;

  id: number;
  entry_number: string;
  journal_id: number;
  journal_code?: string;
  fiscal_year_id: number;
  accounting_period_id: number;
  description: string;
  reference: string | null;
  entry_date: string;
  status: string;
  total_debit: number;
  total_credit: number;
  lines: JournalEntryLine[];
  created_at: string;
  updated_at: string;
}

export interface JournalEntryLine {
  [key: string]: unknown;

  id: number;
  entry_id: number;
  account_id: number;
  account_code?: string;
  account_name?: string;
  debit: number;
  credit: number;
  description: string | null;
}

export const journalEntriesConfig: CrudResourceConfig<JournalEntry> = {
  resource: "accounting/journal-entries",
  tag: "JournalEntry",
  title: "Écritures",
  description: "Écritures comptables",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "entry_number", header: "N°", className: "font-mono text-xs" },
    { key: "journal_code", header: "Journal", accessor: (e) => e.journal_code ?? "—" },
    { key: "entry_date", header: "Date", accessor: (e) => e.entry_date ? e.entry_date.split("T")[0] : "—" },
    { key: "status", header: "Statut", type: "status" },
    { key: "total_debit", header: "Débit", type: "currency" },
    { key: "total_credit", header: "Crédit", type: "currency" },
  ],
  labels: {
    create: "Nouvelle écriture",
    edit: "Modifier l'écriture",
    archive: "Annuler l'écriture",
    reactivate: "Réactiver l'écriture",
  },
  perms: {
    read: "accounting.read",
    create: "accounting.create",
    update: "accounting.update",
    archive: "accounting.validate",
  },
  searchPlaceholder: "Rechercher une écriture…",
  document: {
    lineLabel: "Ligne",
    lineFields: [
      { name: "account_id", label: "Compte", kind: "select", required: true, reference: { source: "accounts", labelKey: "name", valueKey: "id" } },
      { name: "debit", label: "Débit", kind: "currency", min: 0 },
      { name: "credit", label: "Crédit", kind: "currency", min: 0 },
      { name: "description", label: "Libellé", kind: "text" },
    ],
    getLines: (values) => (values.lines as Record<string, unknown>[]) ?? [],
    setLines: (values, lines) => { values.lines = lines; },
    computeTotals: (lines) => [
      { label: "Total Débit", value: lines.reduce((sum, l) => sum + (l.debit as number), 0) },
      { label: "Total Crédit", value: lines.reduce((sum, l) => sum + (l.credit as number), 0) },
      { label: "Équilibre", value: lines.reduce((sum, l) => sum + (l.debit as number) - (l.credit as number), 0) },
    ],
  },
  schema: {
    create: {
      defaultValues: () => ({
        journal_id: null,
        accounting_period_id: null,
        entry_date: new Date().toISOString().split("T")[0],
        description: "",
        reference: "",
        lines: [],
      }),
      fields: [
        { name: "journal_id", label: "Journal", kind: "select", required: true, reference: { source: "accounting/journals", labelKey: "code", valueKey: "id" } },
        { name: "accounting_period_id", label: "Période", kind: "select", required: true, reference: { source: "accounting/accounting-periods", labelKey: "label", valueKey: "id" } },
        { name: "entry_date", label: "Date", kind: "date", required: true },
        { name: "description", label: "Libellé", kind: "textarea", required: true },
        { name: "reference", label: "Référence", kind: "text" },
        { name: "lines", label: "Lignes", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as JournalEntry,
      fields: [
        { name: "journal_id", label: "Journal", kind: "select", required: true, reference: { source: "accounting/journals", labelKey: "code", valueKey: "id" } },
        { name: "accounting_period_id", label: "Période", kind: "select", required: true, reference: { source: "accounting/accounting-periods", labelKey: "label", valueKey: "id" } },
        { name: "entry_date", label: "Date", kind: "date", required: true },
        { name: "description", label: "Libellé", kind: "textarea", required: true },
        { name: "reference", label: "Référence", kind: "text" },
        { name: "lines", label: "Lignes", kind: "lines" },
      ],
    },
  },
  workflowActions: [
    { action: "post", label: "Valider", kind: "default", perm: "accounting.validate", visible: (row) => row.status === "brouillon", confirm: { title: "Valider l'écriture", description: "Confirmer la validation ?", confirmText: "Valider" } },
    { action: "cancel", label: "Annuler", kind: "destructive", perm: "accounting.validate", visible: (row) => row.status === "postee", confirm: { title: "Annuler l'écriture", description: "Annuler l'écriture ?", confirmText: "Annuler", destructive: true } },
    { action: "reverse", label: "Contre-passer", kind: "destructive", perm: "accounting.reverse", visible: (row) => row.status === "postee", confirm: { title: "Contre-passer", description: "Créer une écriture de contre-passation ?", confirmText: "Contre-passer", destructive: true } },
  ],
};