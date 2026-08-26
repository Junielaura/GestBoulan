import { describe, it, expect, expectTypeOf } from "vitest";
import {
  hasPermission,
  hasAllPermissions,
  type Permission,
  type Role,
} from "@/lib/rbac";

describe("rbac — union Permission (correctif M8)", () => {
  it("une permission réellement utilisée est assignable à l'union Permission", () => {
    expectTypeOf<"stock.read">().toMatchTypeOf<Permission>();
    expectTypeOf<"invoice.read">().toMatchTypeOf<Permission>();
    expectTypeOf<"settings.update">().toMatchTypeOf<Permission>();
    expectTypeOf<"traceability.read">().toMatchTypeOf<Permission>();
    expectTypeOf<"recipe.read">().toMatchTypeOf<Permission>();
    expectTypeOf<"payment.read">().toMatchTypeOf<Permission>();
    expectTypeOf<"product_category.read">().toMatchTypeOf<Permission>();
    expectTypeOf<"raw_material_category.read">().toMatchTypeOf<Permission>();
    expectTypeOf<"unit.read">().toMatchTypeOf<Permission>();
  });

  // Si cette ligne ne provoque PAS d'erreur de compilation, l'union est trop large.
  it("une permission inexistante (typo) est refusée à la compilation", () => {
    // @ts-expect-error "quality.rd" n'existe pas dans l'union -> doit échouer au type
    expectTypeOf<"quality.rd">().toMatchTypeOf<Permission>();
    // @ts-expect-error "stock.red" (typo) n'existe pas dans l'union
    expectTypeOf<"stock.red">().toMatchTypeOf<Permission>();
  });
});

describe("rbac — hasPermission (runtime)", () => {
  it("COMPTABLE peut lire la compta mais pas la modifier via quality.block", () => {
    expect(hasPermission("accounting.read", "COMPTABLE")).toBe(true);
    expect(hasPermission("quality.block", "COMPTABLE")).toBe(false);
  });

  it("MAGASINIER peut ajuster le stock mais pas valider les ventes", () => {
    expect(hasPermission("stock.adjust", "MAGASINIER")).toBe(true);
    expect(hasPermission("sales.validate", "MAGASINIER")).toBe(false);
  });

  it("RESPONSABLE_QUALITE peut contrôler la qualité", () => {
    expect(hasPermission("quality.read", "RESPONSABLE_QUALITE")).toBe(true);
    expect(hasPermission("quality.block", "RESPONSABLE_QUALITE")).toBe(true);
  });

  it("hasAllPermissions combine correctement", () => {
    expect(
      hasAllPermissions(["product.read", "raw_material.read"], "MAGASINIER")
    ).toBe(true);
    expect(
      hasAllPermissions(["product.read", "sales.validate"], "MAGASINIER")
    ).toBe(false);
  });

  it("rôle inconnu n'a aucune permission", () => {
    const role = "INCONNU" as Role;
    expect(hasPermission("dashboard.read", role)).toBe(false);
  });
});
