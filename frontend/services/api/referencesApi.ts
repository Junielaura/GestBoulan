import { apiFetch } from "@/lib/http";

export interface Product {
  id: number;
  name: string;
  code: string;
  description: string | null;
  category_id: number | null;
  category_name?: string;
  unit_id: number | null;
  unit_name?: string;
  is_active: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface Category {
  id: number;
  name: string;
  code: string;
  description: string | null;
  is_active: boolean;
}

export interface Unit {
  id: number;
  name: string;
  symbol: string;
}

export interface RawMaterial {
  id: number;
  name: string;
  code: string;
  description: string | null;
  unit_id: number | null;
  unit_name?: string;
  is_active: boolean;
  created_at: string | null;
}

export const referencesApi = {
  // Products
  getProducts: async (params?: { page?: number; limit?: number; category_id?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.category_id) qs.set("category_id", String(params.category_id));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/products${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Product[];
  },

  createProduct: async (data: Partial<Product>) => {
    const res = await apiFetch("/products", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Product;
  },

  // Categories
  getCategories: async () => {
    const res = await apiFetch("/product-categories");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Category[];
  },

  // Units
  getUnits: async () => {
    const res = await apiFetch("/units");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Unit[];
  },

  // Raw materials
  getRawMaterials: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/raw-materials${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as RawMaterial[];
  },

  createRawMaterial: async (data: Partial<RawMaterial>) => {
    const res = await apiFetch("/raw-materials", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as RawMaterial;
  },
};
