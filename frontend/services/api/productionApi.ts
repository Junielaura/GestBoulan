import { apiFetchRaw } from "@/lib/http";

export interface ProductionOrder {
  id: number;
  reference: string;
  product_id: number;
  product_label?: string;
  recipe_version_id: number;
  work_center_id: number | null;
  qty_prevue: number;
  qty_produite: number;
  qty_rejetee: number;
  pertes_qty: number;
  rendement: number | null;
  status: string;
  priority: string;
  is_urgent: boolean;
  date_planifiee: string | null;
}

export const productionApi = {
  getOrders: async (params?: { page?: number; limit?: number; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.status) qs.set("status", params.status);
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetchRaw<{ items: ProductionOrder[]; total: number }>(`/production/orders${query}`);
    if (!res.success || !res.data) throw new Error(res.error || "Erreur");
    return res.data as { items: ProductionOrder[]; total: number };
  },
};