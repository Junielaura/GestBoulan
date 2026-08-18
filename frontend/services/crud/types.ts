import type { ReactNode } from "react";

export type CrudColumnType = "text" | "currency" | "number" | "date" | "status";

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
  | "currency";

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
    source: "units" | "product-categories" | "raw-material-categories";
    labelKey: string;
    valueKey: string;
  };
  /** Valeur lue depuis le référentiel (ex. `unit.label`) pour l'édition */
  editValue?: (row: unknown) => string | number | null;
}
