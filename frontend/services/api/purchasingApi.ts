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
  reference: string | null;
  purchase_order_id: number | null;
  received_at: string | null;
  status: string;
  items?: GoodsReceiptItem[];
  comments?: string | null;
}

export interface GoodsReceiptItem {
  id: number;
  goods_receipt_id: number;
  purchase_order_item_id: number;
  quantity_received: number;
  condition: string;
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

  getGoodsReceipts: async (params?: { page?: number; limit?: number; purchase_order_id?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.purchase_order_id) qs.set("purchase_order_id", String(params.purchase_order_id));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/goods-receipts${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as { items: GoodsReceipt[]; total: number };
  },

  createGoodsReceipt: async (data: Partial<GoodsReceipt>) => {
    const res = await apiFetch(`/goods-receipts`, {
      method: "POST",
      body: JSON.stringify(data),
    });
    if (!res.success) throw new Error(res.error || "Erreur création réception");
    return res.data as GoodsReceipt;
  },

  getGoodsReceipt: async (id: number) => {
    const res = await apiFetch(`/goods-receipts/${id}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as { goods_receipt: GoodsReceipt; items: GoodsReceiptItem[] };
  },
};
