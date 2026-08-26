"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface Recipe {
  [key: string]: unknown;

  id: number;
  code: string;
  label: string;
  product_id: number;
  product_label?: string;
  product_unit_label?: string;
  quantity: number;
  yield: number;
  status: string;
  ingredients: RecipeIngredient[];
  created_at: string;
  updated_at: string;
}

export interface RecipeIngredient {
  [key: string]: unknown;

  id: number;
  raw_material_id: number;
  raw_material_label?: string;
  quantity: number;
  loss_pct: number;
}

export const recipesConfig: CrudResourceConfig<Recipe> = {
  resource: "recipes",
  tag: "Recipe",
  title: "Recettes",
  description: "Gestion des recettes",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "product_label", header: "Produit", accessor: (r) => r.product_label ?? "—" },
    { key: "quantity", header: "Qté", type: "number" },
    { key: "status", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouvelle recette",
    edit: "Modifier la recette",
    archive: "Archiver la recette",
    reactivate: "Réactiver la recette",
  },
  perms: {
    read: "recipe.read",
    create: "recipe.create",
    update: "recipe.update",
    archive: "recipe.delete",
  },
  searchPlaceholder: "Rechercher une recette…",
  document: {
    lineLabel: "Ingrédient",
    lineFields: [
      { name: "raw_material_id", label: "Matière première", kind: "select", required: true, reference: { source: "raw-materials", labelKey: "label", valueKey: "id" } },
      { name: "quantity", label: "Quantité", kind: "number", required: true, min: 0.001 },
      { name: "loss_pct", label: "Perte %", kind: "number", min: 0, max: 100, step: 0.1 },
    ],
    getLines: (values) => (values.ingredients as Record<string, unknown>[]) ?? [],
    setLines: (values, lines) => { values.ingredients = lines; },
    computeTotals: (lines) => [
      { label: "Total ingrédients", value: lines.reduce((sum, l) => sum + (l.quantity as number), 0) },
    ],
  },
  schema: {
    create: {
      defaultValues: () => ({
        code: "",
        label: "",
        product_id: null,
        quantity: 1,
        yield: 1,
        status: "draft",
        ingredients: [],
      }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "product_id", label: "Produit fini", kind: "select", required: true, reference: { source: "products", labelKey: "label", valueKey: "id" } },
        { name: "quantity", label: "Quantité", kind: "number", required: true, min: 1 },
        { name: "yield", label: "Rendement", kind: "number", required: true, min: 0.001, step: 0.01 },
        { name: "status", label: "Statut", kind: "select", options: [{ value: "draft", label: "Brouillon" }, { value: "published", label: "Publiée" }], required: true },
        { name: "ingredients", label: "Ingrédients", kind: "lines" },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Recipe,
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "product_id", label: "Produit fini", kind: "select", required: true, reference: { source: "products", labelKey: "label", valueKey: "id" } },
        { name: "quantity", label: "Quantité", kind: "number", required: true, min: 1 },
        { name: "yield", label: "Rendement", kind: "number", required: true, min: 0.001, step: 0.01 },
        { name: "status", label: "Statut", kind: "select", options: [{ value: "draft", label: "Brouillon" }, { value: "published", label: "Publiée" }], required: true },
        { name: "ingredients", label: "Ingrédients", kind: "lines" },
      ],
    },
  },
  childCreateActions: [
    {
      path: "versions",
      label: "Nouvelle version",
      perm: "recipe.version",
      dialogTitle: "Créer une version",
      fields: [
        { name: "version", label: "Version", kind: "text", required: true, placeholder: "v1.1" },
        { name: "notes", label: "Notes", kind: "textarea" },
      ],
      defaultValues: () => ({ version: "", notes: "" }),
    },
  ],
  workflowActions: [
    { action: "publish", label: "Publier", kind: "default", perm: "recipe.publish", visible: (row) => row.status === "draft", confirm: { title: "Publier la recette", description: "Confirmer la publication ?", confirmText: "Publier" } },
  ],
};