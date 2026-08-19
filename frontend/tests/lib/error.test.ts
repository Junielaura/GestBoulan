import { describe, expect, it } from "vitest";

import { isConflictError } from "@/lib/error";

describe("isConflictError", () => {
  it("retourne false pour null/undefined", () => {
    expect(isConflictError(null)).toBe(false);
    expect(isConflictError(undefined)).toBe(false);
  });

  it("retourne false pour une valeur non objet", () => {
    expect(isConflictError("409")).toBe(false);
    expect(isConflictError(409)).toBe(false);
  });

  it("détecte un statut 409 sans corps structuré", () => {
    expect(isConflictError({ status: 409 })).toBe(true);
  });

  it("détecte un code STALE_VERSION renvoyé par le backend", () => {
    expect(
      isConflictError({
        status: 409,
        data: { error: { code: "STALE_VERSION", message: "version dépassée" } },
      })
    ).toBe(true);
  });

  it("détecte un code CONFLICT", () => {
    expect(
      isConflictError({
        status: 409,
        data: { error: { code: "DUPLICATE_REFERENCE" }, message: "x" },
      })
    ).toBe(true);
  });

  it("ignore une 400 avec code inconnu", () => {
    expect(
      isConflictError({
        status: 400,
        data: { error: { code: "VALIDATION" }, message: "x" },
      })
    ).toBe(false);
  });
});
