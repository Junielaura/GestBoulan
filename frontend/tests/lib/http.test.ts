import { describe, expect, it, vi } from "vitest";

import { apiFetch } from "@/lib/http";

function mockResponse(body: unknown, ok = true, status = 200): Response {
  return {
    ok,
    status,
    json: async () => body,
  } as Response;
}

describe("apiFetch", () => {
  it("propage error.code depuis le corps error de l'AppError backend", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockResponse(
      {
        success: false,
        error: {
          code: "ALREADY_REVERSED",
          message: "Cette écriture a déjà été contre-passée.",
        },
      },
      false,
      409
    )));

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
