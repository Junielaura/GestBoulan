import { describe, expect, it, vi } from "vitest";

import { apiFetch } from "@/lib/http";

describe("apiFetch", () => {
  it("propage error.code depuis le corps error de l'AppError backend", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      json: async () => ({
        success: false,
        error: {
          code: "ALREADY_REVERSED",
          message: "Cette écriture a déjà été contre-passée.",
        },
      }),
    } as any));

    const result = await apiFetch("/ecritures/1/contrepasser");

    expect(result).toEqual({
      success: false,
      status: 409,
      code: "ALREADY_REVERSED",
      error: "Cette écriture a déjà été contre-passée.",
      data: null,
    });

    vi.unstubAllGlobals();
  });
});
