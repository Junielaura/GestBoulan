"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface QualityCriterion {
  [key: string]: unknown;

  id: number;
  code: string;
  label: string;
  description: string | null;
  unit: string | null;
  min_value: number | null;
  max_value: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export const qualityCriteriaConfig: CrudResourceConfig<QualityCriterion> = {
  resource: "quality/criteria",
  tag: "QualityCriterion",
  title: "Critères qualité",
  description: "Critères de contrôle qualité",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "unit", header: "Unité" },
    { key: "min_value", header: "Min" },
    { key: "max_value", header: "Max" },
    { key: "is_active", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouveau critère",
    edit: "Modifier le critère",
    archive: "Archiver le critère",
    reactivate: "Réactiver le critère",
  },
  perms: {
    read: "quality.criterion.read",
    create: "quality.criterion.create",
    update: "quality.criterion.update",
    archive: "quality.criterion.delete",
  },
  searchPlaceholder: "Rechercher un critère…",
  schema: {
    create: {
      defaultValues: () => ({
        code: "",
        label: "",
        description: "",
        unit: "",
        min_value: null,
        max_value: null,
      }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
        { name: "unit", label: "Unité", kind: "text" },
        { name: "min_value", label: "Valeur min", kind: "number", step: 0.01 },
        { name: "max_value", label: "Valeur max", kind: "number", step: 0.01 },
      ],
    },
    update: {
      getValues: (row) => row as unknown as QualityCriterion,
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
        { name: "unit", label: "Unité", kind: "text" },
        { name: "min_value", label: "Valeur min", kind: "number", step: 0.01 },
        { name: "max_value", label: "Valeur max", kind: "number", step: 0.01 },
      ],
    },
  },
  rowClick: true,
};

export interface QualityControl {
  [key: string]: unknown;

  id: number;
  reference: string;
  target_type: string;
  batch_id: number | null;
  batch_reference?: string;
  order_id: number | null;
  order_reference?: string;
  status: string;
  results: QualityControlResult[];
  created_at: string;
  updated_at: string;
}

export interface QualityControlResult {
  [key: string]: unknown;

  id: number;
  criterion_id: number;
  criterion_label?: string;
  measured_value: number;
  is_conform: boolean;
  notes: string | null;
}

export const qualityControlsConfig: CrudResourceConfig<QualityControl> = {
  resource: "quality/controls",
  tag: "QualityControl",
  title: "Contrôles qualité",
  description: "Gestion des contrôles qualité",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "target_type", header: "Type cible" },
    { key: "batch_reference", header: "Lot", accessor: (c) => c.batch_reference ?? (c.order_reference ? `OF-${c.order_reference}` : "—") },
    { key: "status", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouveau contrôle",
    edit: "Modifier le contrôle",
    archive: "Archiver le contrôle",
    reactivate: "Réactiver le contrôle",
  },
  perms: {
    read: "quality.control.read",
    create: "quality.control.create",
    update: "quality.control.update",
    archive: "quality.control.delete",
  },
  searchPlaceholder: "Rechercher un contrôle…",
  document: {
    lineLabel: "Résultat",
    lineFields: [
      { name: "criterion_id", label: "Critère", kind: "select", required: true, reference: { source: "quality/criteria", labelKey: "label", valueKey: "id" } },
      { name: "measured_value", label: "Valeur mesurée", kind: "number", required: true, step: 0.01 },
      { name: "is_conform", label: "Conforme", kind: "checkbox" },
      { name: "notes", label: "Notes", kind: "textarea" },
    ],
    getLines: (values) => (values.results as Record<string, unknown>[]) ?? [],
    setLines: (values, lines) => { values.results = lines; },
    computeTotals: (lines) => [
      { label: "Conformes", value: lines.filter((l) => l.is_conform).length },
      { label: "Non conformes", value: lines.filter((l) => !l.is_conform).length },
    ],
  },
  schema: {
    create: {
      defaultValues: () => ({
        target_type: "batch",
        batch_id: null,
        order_id: null,
        results: [],
      }),
      fields: [
        { name: "target_type", label: "Type de cible", kind: "select", required: true, options: [{ value: "batch", label: "Lot" }, { value: "order", label: "Ordre de fabrication" }] },
        { name: "batch_id", label: "Lot", kind: "select", reference: { source: "batches", labelKey: "reference", valueKey: "id" } },
        { name: "order_id", label: "Ordre de fabrication", kind: "select", reference: { source: "production/orders", labelKey: "reference", valueKey: "id" } },
        { name: "results", label: "Résultats", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as QualityControl,
      fields: [
        { name: "target_type", label: "Type de cible", kind: "select", required: true, options: [{ value: "batch", label: "Lot" }, { value: "order", label: "Ordre de fabrication" }] },
        { name: "batch_id", label: "Lot", kind: "select", reference: { source: "batches", labelKey: "reference", valueKey: "id" } },
        { name: "order_id", label: "Ordre de fabrication", kind: "select", reference: { source: "production/orders", labelKey: "reference", valueKey: "id" } },
        { name: "results", label: "Résultats", kind: "lines" },
      ],
    },
  },
  childCreateActions: [
    {
      path: "results",
      label: "Ajouter résultat",
      perm: "quality.update",
      dialogTitle: "Ajouter un résultat",
      fields: [
        { name: "criterion_id", label: "Critère", kind: "select", required: true, reference: { source: "quality/criteria", labelKey: "label", valueKey: "id" } },
        { name: "measured_value", label: "Valeur mesurée", kind: "number", required: true, step: 0.01 },
        { name: "notes", label: "Notes", kind: "textarea" },
      ],
      defaultValues: () => ({ criterion_id: null, measured_value: 0, notes: "" }),
    },
  ],
  workflowActions: [
    { action: "finalize", label: "Finaliser", kind: "default", perm: "quality.control.finalize", visible: (row) => row.status === "DRAFT", confirm: { title: "Finaliser le contrôle", description: "Confirmer la finalisation ?", confirmText: "Finaliser" } },
  ],
};