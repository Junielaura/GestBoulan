import { describe, expect, it } from "vitest";

import { formatCurrency, formatDate, formatNumber } from "@/lib/format";

describe("format", () => {
  it("formate une monnaie", () => {
    const output = formatCurrency(1500);
    expect(output).toMatch(/500/);
    expect(output).toMatch(/CFA|Fcfa|XOF/);
  });

  it("formate un nombre", () => {
    const output = formatNumber(1234);
    expect(output).toMatch(/234/);
  });

  it("formate une date courte", () => {
    const result = formatDate("2024-01-15T00:00:00.000Z", "short");
    expect(result).toMatch(/\d{2}\/\d{2}\/\d{4}/);
  });
});