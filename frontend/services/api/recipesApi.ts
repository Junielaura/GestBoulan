import { apiFetch } from "@/lib/http";

export interface Recipe {
  id: number;
  code: string;
  label: string;
  product_id: number;
  product?: { id: number; code: string; label: string } | null;
  is_active: boolean;
  current_version?: RecipeVersion | null;
}

export interface RecipeVersion {
  id: number;
  recipe_id: number;
  version: number;
  status: string;
  yield_qty: number;
  prep_minutes: number | null;
  ingredients?: unknown[];
}

export const recipesApi = {
  getRecipes: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch<Recipe[]>(`/recipes${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Recipe[];
  },
};