import { apiFetch } from "@/lib/http";

export interface QualityCriterion {
  id: number;
  code: string;
  name: string;
  description: string | null;
  severity: "low" | "medium" | "high";
  is_active: boolean;
}

export interface QualityControl {
  id: number;
  reference: string;
  target_type: "BATCH" | "ORDER";
  batch_id: number | null;
  order_id: number | null;
  status: string;
  criterion_ids: number[];
  overall_status: string | null;
  release_reason: string | null;
  created_at: string | null;
  updated_at: string | null;
  results: QualityResult[];
}

export interface QualityResult {
  id: number;
  control_id: number;
  criterion_id: number;
  result: string;
  value: number | null;
  notes: string | null;
  created_at: string | null;
}

export const qualityApi = {
  // Criteria
  getCriteria: async () => {
    const res = await apiFetch("/quality/criteria");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as QualityCriterion[];
  },

  createCriterion: async (data: Partial<QualityCriterion>) => {
    const res = await apiFetch("/quality/criteria", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as QualityCriterion;
  },

  // Controls
  getControls: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/quality/controls${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as QualityControl[];
  },

  createControl: async (data: Partial<QualityControl>) => {
    const res = await apiFetch("/quality/controls", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as QualityControl;
  },

  recordResult: async (controlId: number, result: { value: number; status: string; notes?: string }) => {
    const res = await apiFetch(`/quality/controls/${controlId}/results`, { method: "POST", body: result });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },

  finalizeControl: async (controlId: number) => {
    const res = await apiFetch(`/quality/controls/${controlId}/finalize`, { method: "POST" });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },
};
