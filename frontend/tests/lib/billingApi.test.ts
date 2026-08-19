import { describe, expect, it, vi } from "vitest";

import { billingApi } from "@/services/api/billingApi";

describe("billingApi", () => {
  describe("getPayments", () => {
    it("appelle GET /billing/payments et renvoie la réponse paginée sans unwrap items", async () => {
      const fetchMock = vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          success: true,
          items: [
            {
              id: 1,
              reference: "PAY-2026-0001",
              invoice_id: 42,
              payment_method_id: 1,
              amount: 1250.5,
              payment_date: "2026-08-10",
              transaction_id: "TX-1",
              notes: null,
            },
            {
              id: 2,
              reference: "PAY-2026-0002",
              invoice_id: 43,
              payment_method_id: 1,
              amount: 999.0,
              payment_date: "2026-08-11",
              transaction_id: null,
              notes: "OK",
            },
          ],
          total: 2,
          page: 1,
          limit: 100,
        }),
      } as any);

      vi.stubGlobal("fetch", fetchMock);

      const result = await billingApi.getPayments({ page: 1, limit: 100 });

      expect(fetchMock).toHaveBeenCalledTimes(1);
      const [url, init] = fetchMock.mock.calls[0];
      expect(url).toBe("/api/billing/payments?page=1&limit=100");
      expect(init.method).toBe("GET");
      expect(result.items).toHaveLength(2);
      expect(result.total).toBe(2);
      expect(result.items[0].reference).toBe("PAY-2026-0001");
      expect(result.items[0].amount).toBe(1250.5);

      vi.unstubAllGlobals();
    });

    it("propage error.code en cas d'échec (ex: 409)", async () => {
      vi.stubGlobal(
        "fetch",
        vi.fn().mockResolvedValue({
          ok: false,
          status: 409,
          json: async () => ({
            success: false,
            error: {
              code: "PAYMENT_ALREADY_ALLOCATED",
              message: "Paiement déjà alloué.",
            },
          }),
        } as any)
      );

      await expect(billingApi.getPayments({ page: 1, limit: 100 })).rejects.toThrow(
        "Paiement déjà alloué."
      );

      vi.unstubAllGlobals();
    });
  });

  describe("createSupplierInvoice", () => {
    it("poste une facture fournisseur et renvoie l'invoice créé", async () => {
      const fetchMock = vi.fn().mockResolvedValue({
        ok: true,
        status: 201,
        json: async () => ({
          success: true,
          data: {
            id: 99,
            reference: "SUP-2026-0001",
            invoice_type: "fournisseur",
            status: "brouillon",
            issue_date: null,
            due_date: null,
            payment_date: null,
            subtotal: 200,
            tax_amount: 40,
            total_amount: 240,
            discount_amount: 0,
            notes: null,
            customer_id: null,
            supplier_id: 7,
            cancelled_at: null,
          },
        }),
      } as any);

      vi.stubGlobal("fetch", fetchMock);

      const result = await billingApi.createSupplierInvoice({
        supplier_id: 7,
        items: [
          { description: "Farine T65", quantity: 100, unit_price: 2 },
        ],
      });

      expect(fetchMock).toHaveBeenCalledTimes(1);
      const [url, init] = fetchMock.mock.calls[0];
      expect(url).toBe("/api/billing/supplier-invoices");
      expect(init.method).toBe("POST");
      const body = JSON.parse(init.body);
      expect(body.invoice_type).toBe("fournisseur");
      expect(body.supplier_id).toBe(7);
      expect(body.items).toHaveLength(1);
      expect(result.id).toBe(99);
      expect(result.invoice_type).toBe("fournisseur");
      expect(result.supplier_id).toBe(7);

      vi.unstubAllGlobals();
    });
  });
});
