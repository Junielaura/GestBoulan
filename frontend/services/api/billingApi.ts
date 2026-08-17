import { apiFetch } from "@/lib/http";

export interface Invoice {
  id: number;
  reference: string;
  invoice_type: string;
  status: string;
  issue_date: string | null;
  due_date: string | null;
  payment_date: string | null;
  subtotal: number;
  tax_amount: number;
  total_amount: number;
  discount_amount: number;
  notes: string | null;
  customer_id: number | null;
  supplier_id: number | null;
  cancelled_at: string | null;
}

export interface CreditNote {
  id: number;
  reference: string;
  invoice_id: number;
  type: string;
  amount: number;
  issue_date: string | null;
  reason: string | null;
  used_by_payment_id: number | null;
}

export const billingApi = {
  getInvoices: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch<Invoice[]>(`/billing/invoices${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Invoice[];
  },

  getCreditNotes: async () => {
    const res = await apiFetch<CreditNote[]>("/billing/credit-notes");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as CreditNote[];
  },
};