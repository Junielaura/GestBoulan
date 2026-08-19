import { describe, expect, it, vi } from "vitest";

import { accountingApi } from "@/services/api/accountingApi";

const JE_BASE = {
  id: 1,
  entry_number: "EC-2026-0001",
  journal_id: 1,
  journal_code: "ACH",
  fiscal_year_id: 1,
  accounting_period_id: 1,
  description: "Facture fournisseur",
  reference: "SUP-1",
  entry_date: "2026-08-10",
  status: "postee",
  total_debit: 120.0,
  total_credit: 0,
  created_by_user_id: 1,
  posted_at: "2026-08-10T10:00:00",
  created_at: "2026-08-10T09:00:00",
  lines: [
    {
      id: 10,
      entry_id: 1,
      account_id: 601,
      account_code: "601",
      account_name: "Achats",
      debit: 100,
      credit: 0,
      description: null,
    },
  ],
};

describe("accountingApi", () => {
  describe("getJournalEntries", () => {
    it("appelle GET /accounting/journal-entries et renvoie la pagination", async () => {
      const fetchMock = vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          success: true,
          items: [JE_BASE],
          total: 1,
          page: 1,
          limit: 100,
        }),
      } as any);

      vi.stubGlobal("fetch", fetchMock);

      const result = await accountingApi.getJournalEntries({ page: 1, limit: 100 });

      expect(fetchMock).toHaveBeenCalledTimes(1);
      const [url, init] = fetchMock.mock.calls[0];
      expect(url).toBe("/api/accounting/journal-entries?page=1&limit=100");
      expect(init.method).toBe("GET");
      expect(result.items).toHaveLength(1);
      expect(result.total).toBe(1);

      vi.unstubAllGlobals();
    });
  });

  describe("reverseJournalEntry", () => {
    it("retourne {success:true, data} sur succès (201)", async () => {
      const reversed = { ...JE_BASE, status: "annulee", id: 2, entry_number: "EC-2026-0002" };
      const fetchMock = vi.fn().mockResolvedValue({
        ok: true,
        status: 201,
        json: async () => ({
          success: true,
          data: reversed,
        }),
      } as any);

      vi.stubGlobal("fetch", fetchMock);

      const res = await accountingApi.reverseJournalEntry(1);

      const [url, init] = fetchMock.mock.calls[0];
      expect(url).toBe("/api/accounting/journal-entries/1/reverse");
      expect(init.method).toBe("POST");
      expect(res.success).toBe(true);
      expect(res.data?.id).toBe(2);
      expect(res.code).toBeUndefined();

      vi.unstubAllGlobals();
    });

    it("renvoie {success:false, code: ALREADY_REVERSED} sur 409 (sans throw)", async () => {
      const fetchMock = vi.fn().mockResolvedValue({
        ok: false,
        status: 409,
        json: async () => ({
          success: false,
          error: {
            code: "ALREADY_REVERSED",
            message: "Cette écriture a déjà été contre-passée.",
          },
        }),
      } as any);

      vi.stubGlobal("fetch", fetchMock);

      const res = await accountingApi.reverseJournalEntry(1);

      expect(res.success).toBe(false);
      expect(res.code).toBe("ALREADY_REVERSED");
      expect(res.error).toBe("Cette écriture a déjà été contre-passée.");

      vi.unstubAllGlobals();
    });
  });
});
