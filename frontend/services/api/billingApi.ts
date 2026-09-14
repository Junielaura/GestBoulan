import { apiFetch, apiFetchRaw } from "@/lib/http";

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

export interface Payment {
  id: number;
  reference: string;
  invoice_id: number;
  payment_method_id: number;
  amount: number;
  payment_date: string;
  transaction_id: string | null;
  notes: string | null;
}

export interface SupplierInvoiceItemPayload {
  description: string;
  quantity: number;
  unit_price: number;
}

export interface SupplierInvoiceCreatePayload {
  supplier_id: number;
  items: SupplierInvoiceItemPayload[];
}

function toQuery(params?: Record<string, string | number | undefined>): string {
  if (!params) return "";
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
  }
  const s = qs.toString();
  return s ? `?${s}` : "";
}

export const billingApi = {
  getInvoices: async (params?: { page?: number; limit?: number }) => {
    const query = toQuery({
      page: params?.page,
      limit: params?.limit,
    });
    const res = await apiFetchRaw<{ items: Invoice[]; total: number }>(`/billing/invoices${query}`);
    if (!res.success || !res.data) throw new Error(res.error || "Erreur");
    return res.data as { items: Invoice[]; total: number };
  },

  getCreditNotes: async () => {
    const res = await apiFetch<CreditNote[]>("/billing/credit-notes");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as CreditNote[];
  },

  getPayments: async (params?: { page?: number; limit?: number }) => {
    const query = toQuery({
      page: params?.page,
      limit: params?.limit,
    });
    const res = await apiFetchRaw<{
      items: Payment[];
      total: number;
      page: number;
      limit: number;
    }>(`/billing/payments${query}`);
    if (!res.success || !res.data) throw new Error(res.error || "Erreur");
    return res.data;
  },

  getLettrageStats: async (params?: { page?: number; limit?: number }) => {
    const query = toQuery({
      page: params?.page,
      limit: params?.limit,
    });
    const res = await apiFetchRaw<{
      items: {
        total_lettrage: number;
        payed_invoices: number;
        pending_lettrage: number;
        total_unpaid: number;
      };
      total: number;
      page: number;
      limit: number;
    }>(`/billing/lettrage-stats${query}`);
    if (!res.success || !res.data) throw new Error(res.error || "Erreur");
    return res.data;
  },

  createLettrage: async (data: {payment_id: number; invoice_id: number; amount: number; reference: string}) => {
    const res = await apiFetch<{success: boolean; data: any}>("/billing/lettrage", {method: "POST", body: data});
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },

  createSupplierInvoice: async (payload: SupplierInvoiceCreatePayload) => {
    const res = await apiFetch<Invoice>("/billing/supplier-invoices", {
      method: "POST",
      body: {
        invoice_type: "fournisseur",
        ...payload,
      },
    });
    if (!res.success || !res.data) throw new Error(res.error || "Erreur");
    return res.data as Invoice;
  },
};