import { describe, expect, it } from "vitest";

import { buildZodSchema } from "@/services/crud/schema";
import type { CrudFormField } from "@/services/crud/types";

const baseFields: CrudFormField[] = [
  { name: "label", label: "Libellé", kind: "text", required: true },
  { name: "code", label: "Code", kind: "text", required: true },
  { name: "sale_price", label: "Prix", kind: "currency", min: 0 },
  { name: "stock_min", label: "Stock", kind: "number", min: 0 },
  { name: "is_finished", label: "Fini", kind: "checkbox" },
  { name: "category_id", label: "Catégorie", kind: "select" },
];

describe("buildZodSchema", () => {
  it("rejette un champ texte requis vide", () => {
    const schema = buildZodSchema(baseFields);
    const result = schema.safeParse({
      label: "",
      code: "P-001",
      sale_price: 100,
      stock_min: 0,
      is_finished: true,
      category_id: 1,
    });
    expect(result.success).toBe(false);
  });

  it("accepte des valeurs valides", () => {
    const schema = buildZodSchema(baseFields);
    const result = schema.safeParse({
      label: "Baguette",
      code: "P-001",
      sale_price: 1.2,
      stock_min: 10,
      is_finished: true,
      category_id: 2,
    });
    expect(result.success).toBe(true);
  });

  it("rejette un nombre négatif sur min", () => {
    const schema = buildZodSchema(baseFields);
    const result = schema.safeParse({
      label: "X",
      code: "P-001",
      sale_price: -5,
      stock_min: 0,
      is_finished: true,
      category_id: 1,
    });
    expect(result.success).toBe(false);
  });

  it("accepte un champ optionnel null", () => {
    const schema = buildZodSchema(baseFields);
    const result = schema.safeParse({
      label: "X",
      code: "P-001",
      sale_price: 0,
      stock_min: 0,
      is_finished: true,
      category_id: null,
    });
    expect(result.success).toBe(true);
  });

  it("convertit une chaîne en nombre pour currency", () => {
    const schema = buildZodSchema(baseFields);
    const result = schema.safeParse({
      label: "X",
      code: "P-001",
      sale_price: "12.5",
      stock_min: "0",
      is_finished: true,
      category_id: 1,
    });
    expect(result.success).toBe(true);
    if (result.success) {
      expect(typeof result.data.sale_price).toBe("number");
    }
  });

  it("accepte kind:'lines' avec tableau d'objets et défaut []", () => {
    const fields: CrudFormField[] = [
      { name: "items", label: "Lignes", kind: "lines" },
    ];
    const schema = buildZodSchema(fields);
    const result = schema.safeParse({ items: [{ qty: 2 }, { qty: 3 }] });
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.items).toHaveLength(2);
    }
  });

  it("kind:'lines' absent → défaut []", () => {
    const fields: CrudFormField[] = [
      { name: "items", label: "Lignes", kind: "lines" },
    ];
    const schema = buildZodSchema(fields);
    const result = schema.safeParse({});
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.items).toEqual([]);
    }
  });
});