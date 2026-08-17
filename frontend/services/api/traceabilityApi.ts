import { apiFetch } from "@/lib/http";

export interface TraceUpstreamItem {
  batch_id: number;
  reference: string;
  quantity: number | null;
}

export const traceabilityApi = {
  getUpstream: async (batchId: number): Promise<TraceUpstreamItem[]> => {
    const res = await apiFetch<TraceUpstreamItem[]>(`/traceability/batch/${batchId}/upstream`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as TraceUpstreamItem[];
  },
};