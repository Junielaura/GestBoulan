import { apiFetch } from "@/lib/http";

export interface Supplier {
  id: number;
  name: string;
  email: string | null;
  phone: string | null;
  address: string | null;
  is_active: boolean;
  created_at: string | null;
}

export interface PurchaseOrder {
  id: number;
  reference: string;
  supplier_id: number;
  supplier_name?: string;
  status: string;
  delivered_qty: number;
  comment: string | null;
}

export interface GoodsReceipt {
  id: number;
  receipt_number: string | null;
  order_id: number | null;
  received_at: string | null;
  status: string;
  notes: string | null;
}

export const purchasingApi = {
  getSuppliers: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/suppliers${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Supplier[];
  },

  getOrders: async (params?: { page?: number; limit?: number; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.status) qs.set("status", params.status);
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/purchase-orders${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as PurchaseOrder[];
  },

  getGoodsReceipts: async () => {
    const res = await apiFetch("/goods-receipts");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as GoodsReceipt[];
  },
};
