import { apiFetch } from "@/lib/http";

export interface StockBatch {
  id: number;
  reference: string;
  material_id: number | null;
  product_id: number | null;
  production_order_id: number | null;
  parent_batch_id: number | null;
  location_id: number | null;
  received_at: string | null;
  expiry_date: string | null;
  supplier_id: number | null;
  status: string;
  quantity: number;
}

export interface StockMaterial {
  id: number;
  reference: string;
  label: string;
  quantity: number;
}

export const stockApi = {
  getBatches: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch<StockBatch[]>(`/stock/batches${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as StockBatch[];
  },

  getMaterials: async () => {
    const res = await apiFetch<StockMaterial[]>("/stock/materials");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as StockMaterial[];
  },
};