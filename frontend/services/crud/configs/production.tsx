"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface WorkCenter {
  [key: string]: unknown;

  id: number;
  code: string;
  label: string;
  description: string | null;
  is_active: boolean;
  deactivated_at: string | null;
  created_at: string;
  updated_at: string;
}

export const workCentersConfig: CrudResourceConfig<WorkCenter> = {
  resource: "production/work-centers",
  tag: "WorkCenter",
  title: "Postes de travail",
  description: "Postes de travail de production",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "description", header: "Description" },
    { key: "is_active", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouveau poste",
    edit: "Modifier le poste",
    archive: "Archiver le poste",
    reactivate: "Réactiver le poste",
  },
  perms: {
    read: "production.read",
    create: "production.create",
    update: "production.update",
    archive: "production.delete",
  },
  searchPlaceholder: "Rechercher un poste…",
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
      getValues: (row) => row as unknown as WorkCenter,
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
  },
  rowClick: true,
};

export interface ProductionOrder {
  [key: string]: unknown;

  id: number;
  reference: string;
  recipe_id: number;
  recipe_label?: string;
  planned_quantity: number;
  order_date: string;
  status: string;
  items: ProductionOrderItem[];
  created_at: string;
  updated_at: string;
}

export interface ProductionOrderItem {
  [key: string]: unknown;

  id: number;
  raw_material_id: number;
  raw_material_label?: string;
  quantity: number;
}

export const productionOrdersConfig: CrudResourceConfig<ProductionOrder> = {
  resource: "production/orders",
  tag: "ProductionOrder",
  title: "Ordres de fabrication",
  description: "Gestion des ordres de fabrication",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" /></svg>,
  actionsPlacement: "table",
  columns: [
    { key: "reference", header: "N°", className: "font-mono text-xs" },
    { key: "recipe_label", header: "Recette", accessor: (o) => o.recipe_label ?? "—" },
    { key: "planned_quantity", header: "Qté prévue", type: "number" },
    { key: "order_date", header: "Date", accessor: (o) => o.order_date ? o.order_date.split("T")[0] : "—" },
    { key: "status", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouvel ordre",
    edit: "Modifier l'ordre",
    archive: "Annuler l'ordre",
    reactivate: "Réactiver l'ordre",
  },
  perms: {
    read: "production.read",
    create: "production.create",
    update: "production.update",
    archive: "production.cancel",
  },
  searchPlaceholder: "Rechercher un ordre…",
  schema: {
    create: {
      defaultValues: () => ({
        recipe_id: null,
        planned_quantity: 1,
        order_date: new Date().toISOString().split("T")[0],
      }),
      fields: [
        { name: "recipe_id", label: "Recette", kind: "select", required: true, reference: { source: "recipes", labelKey: "label", valueKey: "id" } },
        { name: "planned_quantity", label: "Quantité prévue", kind: "number", required: true, min: 1 },
        { name: "order_date", label: "Date", kind: "date", required: true },
      ],
    },
    update: {
      getValues: (row) => row as unknown as ProductionOrder,
      fields: [
        { name: "recipe_id", label: "Recette", kind: "select", required: true, reference: { source: "recipes", labelKey: "label", valueKey: "id" } },
        { name: "planned_quantity", label: "Quantité prévue", kind: "number", required: true, min: 1 },
        { name: "order_date", label: "Date", kind: "date", required: true },
      ],
    },
  },
  workflowActions: [
    { action: "plan", label: "Planifier", kind: "default", perm: "production.plan", visible: (row) => row.status === "brouillon", confirm: { title: "Planifier", description: "Planifier cet ordre ?", confirmText: "Planifier" } },
    { action: "validate", label: "Valider", kind: "default", perm: "production.validate", visible: (row) => row.status === "planifie", confirm: { title: "Valider", description: "Valider l'ordre ?", confirmText: "Valider" } },
    { action: "prepare", label: "Préparer", kind: "default", perm: "production.start", visible: (row) => row.status === "valide", confirm: { title: "Préparer", description: "Passer en préparation ?", confirmText: "Préparer" } },
    { action: "start", label: "Démarrer", kind: "default", perm: "production.start", visible: (row) => row.status === "preparation", confirm: { title: "Démarrer", description: "Démarrer la production ?", confirmText: "Démarrer" } },
    { action: "to-quality", label: "Contrôle qualité", kind: "default", perm: "production.to_quality", visible: (row) => row.status === "en_production", confirm: { title: "Envoyer en contrôle", description: "Envoyer en contrôle qualité ?", confirmText: "Envoyer" } },
    { action: "complete", label: "Terminer", kind: "default", perm: "production.complete", visible: (row) => row.status === "controle_qualite", confirm: { title: "Terminer", description: "Terminer la production ?", confirmText: "Terminer" } },
    { action: "losses", label: "Déclarer pertes", kind: "default", perm: "production.losses", visible: (row) => row.status === "preparation" || row.status === "en_production", confirm: { title: "Déclarer les pertes", description: "Saisir les pertes ?", confirmText: "Saisir" } },
    { action: "release", label: "Libérer", kind: "default", perm: "production.release", visible: (row) => row.status === "termine", confirm: { title: "Libérer", description: "Libérer l'ordre ?", confirmText: "Libérer" } },
    { action: "cancel", label: "Annuler", kind: "destructive", perm: "production.cancel", visible: (row) => ["brouillon", "planifie", "valide", "preparation"].includes(row.status), confirm: { title: "Annuler", description: "Annuler l'ordre ?", confirmText: "Annuler", destructive: true } },
  ],
};