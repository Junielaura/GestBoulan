import { Boxes, Briefcase, Package, Scale, Tags } from "lucide-react";

import { CrudResourceConfig } from "@/services/crud/types";

export interface Category {
  id: number;
  code: string;
  label: string;
  description: string | null;
  is_active: boolean;
  version: number;
}

export interface Unit {
  id: number;
  code: string;
  label: string;
  is_active: boolean;
  version: number;
}

export interface Product {
  id: number;
  reference: string;
  label: string;
  category_id: number | null;
  category_label: string | null;
  unit_id: number;
  unit_label: string | null;
  sale_price: number;
  packaging: string | null;
  stock_min: number;
  stock_alert: number;
  is_finished: boolean;
  is_active: boolean;
  version: number;
}

export interface RawMaterial {
  id: number;
  reference: string;
  label: string;
  category_id: number | null;
  category_label: string | null;
  unit_id: number;
  unit_label: string | null;
  purchase_price: number;
  packaging: string | null;
  stock_min: number;
  stock_alert: number;
  is_finished: boolean;
  is_active: boolean;
  version: number;
}

const STATUS_COL = {
  key: "is_active",
  header: "Statut",
  type: "status",
  accessor: (row: { is_active: boolean }) => (row.is_active ? "Actif" : "Archivé"),
} as const;

export const productCategoriesConfig: CrudResourceConfig<Category> = {
  resource: "product-categories",
  tag: "ProductCategory",
  title: "Catégories de produits",
  description: "Référentiel des catégories de produits finis",
  icon: <Tags className="h-5 w-5" />,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "description", header: "Description" },
    { ...STATUS_COL, accessor: undefined } as never,
  ],
  labels: {
    create: "Nouvelle catégorie",
    edit: "Modifier la catégorie",
    archive: "Archiver la catégorie",
    reactivate: "Réactiver la catégorie",
  },
  perms: {
    read: "product_category.read",
    create: "product_category.create",
    update: "product_category.update",
    archive: "product_category.delete",
  },
  searchPlaceholder: "Rechercher une catégorie…",
  schema: {
    create: {
      defaultValues: () => ({ code: "", label: "", description: "" }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true, placeholder: "ex. CAT-PAINS" },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
    update: {
      getValues: (row) => {
        const r = row as Category;
        return { code: r.code, label: r.label, description: r.description ?? "" };
      },
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
  },
  rowClick: true,
};

export const rawMaterialCategoriesConfig: CrudResourceConfig<Category> = {
  resource: "raw-material-categories",
  tag: "RawMaterialCategory",
  title: "Catégories de matières",
  description: "Référentiel des catégories de matières premières",
  icon: <Boxes className="h-5 w-5" />,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "description", header: "Description" },
    { ...STATUS_COL, accessor: undefined } as never,
  ],
  labels: {
    create: "Nouvelle catégorie",
    edit: "Modifier la catégorie",
    archive: "Archiver la catégorie",
    reactivate: "Réactiver la catégorie",
  },
  perms: {
    read: "raw_material_category.read",
    create: "raw_material_category.create",
    update: "raw_material_category.update",
    archive: "raw_material_category.delete",
  },
  searchPlaceholder: "Rechercher une catégorie…",
  schema: {
    create: {
      defaultValues: () => ({ code: "", label: "", description: "" }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
    update: {
      getValues: (row) => {
        const r = row as Category;
        return { code: r.code, label: r.label, description: r.description ?? "" };
      },
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
      ],
    },
  },
  rowClick: true,
};

export const unitsConfig: CrudResourceConfig<Unit> = {
  resource: "units",
  tag: "Unit",
  title: "Unités",
  description: "Référentiel des unités de mesure",
  icon: <Scale className="h-5 w-5" />,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { ...STATUS_COL, accessor: undefined } as never,
  ],
  labels: {
    create: "Nouvelle unité",
    edit: "Modifier l'unité",
    archive: "Archiver l'unité",
    reactivate: "Réactiver l'unité",
  },
  perms: {
    read: "unit.read",
    create: "unit.create",
    update: "unit.update",
    archive: "unit.delete",
  },
  searchPlaceholder: "Rechercher une unité…",
  schema: {
    create: {
      defaultValues: () => ({ code: "", label: "" }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true, placeholder: "ex. KG" },
        { name: "label", label: "Libellé", kind: "text", required: true, placeholder: "ex. Kilogramme" },
      ],
    },
    update: {
      getValues: (row) => {
        const r = row as Unit;
        return { code: r.code, label: r.label };
      },
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
      ],
    },
  },
  rowClick: true,
};

export const productsConfig: CrudResourceConfig<Product> = {
  resource: "products",
  tag: "Product",
  title: "Produits",
  description: "Catalogue des produits finis",
  icon: <Package className="h-5 w-5" />,
  actionsPlacement: "header",
  columns: [
    { key: "reference", header: "Référence", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    {
      key: "category_label",
      header: "Catégorie",
      accessor: (p) => p.category_label ?? "—",
    },
    {
      key: "unit_label",
      header: "Unité",
      accessor: (p) => p.unit_label ?? "—",
    },
    { key: "sale_price", header: "Prix de vente", type: "currency" },
    { ...STATUS_COL, accessor: undefined } as never,
  ],
  labels: {
    create: "Nouveau produit",
    edit: "Modifier le produit",
    archive: "Archiver le produit",
    reactivate: "Réactiver le produit",
  },
  perms: {
    read: "product.read",
    create: "product.create",
    update: "product.update",
    archive: "product.delete",
  },
  searchPlaceholder: "Rechercher un produit…",
  schema: {
    create: {
      defaultValues: () => ({
        reference: "",
        label: "",
        category_id: null,
        unit_id: null,
        sale_price: 0,
        packaging: "",
        stock_min: 0,
        stock_alert: 0,
        is_finished: true,
      }),
      fields: [
        { name: "reference", label: "Référence", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        {
          name: "category_id",
          label: "Catégorie",
          kind: "select",
          reference: { source: "product-categories", labelKey: "label", valueKey: "id" },
        },
        {
          name: "unit_id",
          label: "Unité",
          kind: "select",
          required: true,
          reference: { source: "units", labelKey: "label", valueKey: "id" },
        },
        { name: "sale_price", label: "Prix de vente", kind: "currency", min: 0, step: 0.01 },
        { name: "packaging", label: "Conditionnement", kind: "text", placeholder: "ex. Boîte de 12" },
        { name: "stock_min", label: "Stock minimum", kind: "number", min: 0, step: 0.01 },
        { name: "stock_alert", label: "Seuil d'alerte", kind: "number", min: 0, step: 0.01 },
        { name: "is_finished", label: "Produit fini", kind: "checkbox" },
      ],
    },
    update: {
      getValues: (row) => {
        const r = row as Product;
        return {
          reference: r.reference,
          label: r.label,
          category_id: r.category_id,
          unit_id: r.unit_id,
          sale_price: r.sale_price,
          packaging: r.packaging ?? "",
          stock_min: r.stock_min,
          stock_alert: r.stock_alert,
          is_finished: r.is_finished,
        };
      },
      fields: [
        { name: "reference", label: "Référence", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        {
          name: "category_id",
          label: "Catégorie",
          kind: "select",
          reference: { source: "product-categories", labelKey: "label", valueKey: "id" },
          editValue: (row) => (row as Product).category_id,
        },
        {
          name: "unit_id",
          label: "Unité",
          kind: "select",
          required: true,
          reference: { source: "units", labelKey: "label", valueKey: "id" },
          editValue: (row) => (row as Product).unit_id,
        },
        { name: "sale_price", label: "Prix de vente", kind: "currency", min: 0, step: 0.01 },
        { name: "packaging", label: "Conditionnement", kind: "text" },
        { name: "stock_min", label: "Stock minimum", kind: "number", min: 0, step: 0.01 },
        { name: "stock_alert", label: "Seuil d'alerte", kind: "number", min: 0, step: 0.01 },
        { name: "is_finished", label: "Produit fini", kind: "checkbox" },
      ],
    },
  },
  rowClick: true,
};

export const rawMaterialsConfig: CrudResourceConfig<RawMaterial> = {
  resource: "raw-materials",
  tag: "RawMaterial",
  title: "Matières premières",
  description: "Référentiel des matières premières",
  icon: <Briefcase className="h-5 w-5" />,
  actionsPlacement: "header",
  columns: [
    { key: "reference", header: "Référence", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    {
      key: "category_label",
      header: "Catégorie",
      accessor: (m) => m.category_label ?? "—",
    },
    {
      key: "unit_label",
      header: "Unité",
      accessor: (m) => m.unit_label ?? "—",
    },
    { key: "purchase_price", header: "Prix d'achat", type: "currency" },
    { ...STATUS_COL, accessor: undefined } as never,
  ],
  labels: {
    create: "Nouvelle matière",
    edit: "Modifier la matière",
    archive: "Archiver la matière",
    reactivate: "Réactiver la matière",
  },
  perms: {
    read: "raw_material.read",
    create: "raw_material.create",
    update: "raw_material.update",
    archive: "raw_material.delete",
  },
  searchPlaceholder: "Rechercher une matière…",
  schema: {
    create: {
      defaultValues: () => ({
        reference: "",
        label: "",
        category_id: null,
        unit_id: null,
        purchase_price: 0,
        packaging: "",
        stock_min: 0,
        stock_alert: 0,
        is_finished: false,
      }),
      fields: [
        { name: "reference", label: "Référence", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        {
          name: "category_id",
          label: "Catégorie",
          kind: "select",
          reference: { source: "raw-material-categories", labelKey: "label", valueKey: "id" },
        },
        {
          name: "unit_id",
          label: "Unité",
          kind: "select",
          required: true,
          reference: { source: "units", labelKey: "label", valueKey: "id" },
        },
        { name: "purchase_price", label: "Prix d'achat", kind: "currency", min: 0, step: 0.01 },
        { name: "packaging", label: "Conditionnement", kind: "text" },
        { name: "stock_min", label: "Stock minimum", kind: "number", min: 0, step: 0.01 },
        { name: "stock_alert", label: "Seuil d'alerte", kind: "number", min: 0, step: 0.01 },
        { name: "is_finished", label: "Produit fini", kind: "checkbox" },
      ],
    },
    update: {
      getValues: (row) => {
        const r = row as RawMaterial;
        return {
          reference: r.reference,
          label: r.label,
          category_id: r.category_id,
          unit_id: r.unit_id,
          purchase_price: r.purchase_price,
          packaging: r.packaging ?? "",
          stock_min: r.stock_min,
          stock_alert: r.stock_alert,
          is_finished: r.is_finished,
        };
      },
      fields: [
        { name: "reference", label: "Référence", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        {
          name: "category_id",
          label: "Catégorie",
          kind: "select",
          reference: { source: "raw-material-categories", labelKey: "label", valueKey: "id" },
          editValue: (row) => (row as RawMaterial).category_id,
        },
        {
          name: "unit_id",
          label: "Unité",
          kind: "select",
          required: true,
          reference: { source: "units", labelKey: "label", valueKey: "id" },
          editValue: (row) => (row as RawMaterial).unit_id,
        },
        { name: "purchase_price", label: "Prix d'achat", kind: "currency", min: 0, step: 0.01 },
        { name: "packaging", label: "Conditionnement", kind: "text" },
        { name: "stock_min", label: "Stock minimum", kind: "number", min: 0, step: 0.01 },
        { name: "stock_alert", label: "Seuil d'alerte", kind: "number", min: 0, step: 0.01 },
        { name: "is_finished", label: "Produit fini", kind: "checkbox" },
      ],
    },
  },
  rowClick: true,
};