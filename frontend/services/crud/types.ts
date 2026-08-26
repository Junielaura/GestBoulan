import type { ReactNode } from "react";

export type CrudColumnType = "text" | "currency" | "number" | "date" | "status";

/** Base entity with index signature for Record<string, unknown> compatibility */
export interface EntityBase {
  [key: string]: unknown;
}

export interface CrudColumn<T> {
  key: string;
  header: string;
  type?: CrudColumnType;
  sortable?: boolean;
  className?: string;
  accessor?: (row: T) => ReactNode;
}

export interface CrudAction<T> {
  label: string;
  kind?: "default" | "destructive";
  perm?: string;
  /** Affichage conditionnel (ex. statut de la ligne) */
  visible?: (row: T) => boolean;
  /** Demander confirmation avant exécution */
  confirm?: {
    title: string;
    description: string;
    confirmText?: string;
    destructive?: boolean;
  };
  onClick: (row: T) => void;
}

export interface CrudLabels {
  create: string;
  edit: string;
  archive: string;
  reactivate: string;
  detail?: string;
  confirmArchive?: string;
  confirmReactivate?: string;
}

export interface CrudPerms {
  read: string;
  create: string;
  update: string;
  archive: string;
}

export interface CrudResourceConfig<T, TCreate = Record<string, unknown>, TUpdate = Record<string, unknown>> {
  resource: string;
  tag: string;
  title: string;
  description?: string;
  icon?: ReactNode;
  columns: CrudColumn<T>[];
  labels: CrudLabels;
  perms: CrudPerms;
  searchKeys?: string[];
  searchPlaceholder?: string;
  schema: CrudFormSchema<TCreate, TUpdate>;
  extraActions?: CrudAction<T>[];
  detailPanel?: (row: T) => ReactNode;
  rowClick?: boolean;
  /** "table" = bouton « Ajouter … » au-dessus du tableau (défaut des nouveaux modules) ; "header" = dans PageHeader */
  actionsPlacement?: "header" | "table";
  /** Active le mode DocumentFormDialog (en-tête + lignes) */
  document?: DocumentConfig;
  /** Normalise une réponse tableau brut en pagination */
  listAdapter?: (data: unknown) => { items: T[]; total: number; page: number; limit: number };
  /** Transitions de workflow déclaratives (actions de ligne) */
  workflowActions?: WorkflowAction<T>[];
  /** Mini-formulaires de création enfant (ex. résultats qualité, paiement facture) */
  childCreateActions?: ChildCreateAction<T>[];
  /** Défaut true ; false si pas de DELETE backend (emplacements, rôles, écritures…) */
  archiveable?: boolean;
  /** Défaut true ; false si pas de PUT backend */
  editable?: boolean;
  /** Module d'audit backend pour le panneau « Détails » (ex. "sales-orders"). Par défaut dérivé de `resource`. */
  auditModule?: string;
  /** Rendu sans AppShell (pour pages à onglets) */
  embedded?: boolean;
}

export interface CrudFormSchema<TCreate, TUpdate> {
  create: { defaultValues: () => TCreate; fields: CrudFormField[] };
  update: { getValues: (row: unknown) => TUpdate; fields: CrudFormField[] };
}

export type CrudFormFieldKind =
  | "text"
  | "number"
  | "select"
  | "textarea"
  | "checkbox"
  | "date"
  | "currency"
  | "lines";

export type CrudReferenceSource =
  | "units"
  | "product-categories"
  | "raw-material-categories"
  | "suppliers"
  | "customers"
  | "products"
  | "raw-materials"
  | "work-centers"
  | "payment-methods"
  | "recipes"
  | "accounts"
  | "stock/locations"
  | "batches"
  | "production/orders"
  | "quality/criteria"
  | "billing/invoices"
  | "sales/customers"
  | "purchase-orders"
  | "roles"
  | "permissions"
  | "accounting/fiscal-years"
  | "accounting/accounting-periods"
  | "accounting/journals";

export interface CrudFormField {
  name: string;
  label: string;
  kind: CrudFormFieldKind;
  required?: boolean;
  placeholder?: string;
  min?: number;
  max?: number;
  step?: number;
  options?: { value: string | number; label: string }[];
  /** Pour les selects alimentés par un référentiel */
  reference?: {
    source: CrudReferenceSource;
    labelKey: string;
    valueKey: string;
  };
  /** Valeur lue depuis le référentiel (ex. `unit.label`) pour l'édition */
  editValue?: (row: unknown) => string | number | null;
}

export interface FormDialogState<T> {
  open: boolean;
  mode: "create" | "edit";
  row?: T;
}

export interface ChildActionState<T> {
  action: ChildCreateAction<T>;
  row: T;
  defaultValues: Record<string, unknown>;
}

export interface WorkflowAction<T> {
  /** Nom de l'action backend, ex. "send", "validate", "post" */
  action: string;
  label: string;
  kind?: "default" | "destructive";
  perm?: string;
  confirm?: CrudAction<T>["confirm"];
  visible?: (row: T) => boolean;
}

export interface ChildCreateAction<T> {
  /** Sous-chemin backend, ex. "results", "pay", "versions" */
  path: string;
  label: string;
  kind?: "default" | "destructive";
  perm?: string;
  dialogTitle: string;
  fields: CrudFormField[];
  defaultValues: (row?: T) => Record<string, unknown>;
  visible?: (row: T) => boolean;
}

export interface DocumentConfig {
  /** Libellé d'une ligne, ex. "Ligne" */
  lineLabel: string;
  /** Colonnes de la grille de lignes */
  lineFields: CrudFormField[];
  /** Extrait les lignes depuis les valeurs du formulaire */
  getLines: (values: Record<string, unknown>) => Record<string, unknown>[];
  /** Réinjecte les lignes éditées dans les valeurs du formulaire */
  setLines: (values: Record<string, unknown>, lines: Record<string, unknown>[]) => void;
  /** Totaux calculés (ex. Total HT, TVA, TTC) */
  computeTotals?: (lines: Record<string, unknown>[]) => { label: string; value: number }[];
}
