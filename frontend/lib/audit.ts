import { apiFetch } from "@/lib/http";

export interface AuditEntry {
  id: number;
  user_id: number | null;
  username: string | null;
  action: string;
  module: string;
  entity: string;
  entity_id: string | null;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  timestamp: string | null;
  ip_address: string | null;
}

export interface AuditQuery {
  module?: string;
  entity?: string;
  entity_id?: string | number;
  page?: number;
  limit?: number;
}

export const getAuditLogs = async (query: AuditQuery = {}): Promise<AuditEntry[]> => {
  const params = new URLSearchParams();
  if (query.module) params.set("module", query.module);
  if (query.entity) params.set("entity", query.entity);
  if (query.entity_id !== undefined) params.set("entity_id", String(query.entity_id));
  params.set("page", String(query.page ?? 1));
  params.set("limit", String(query.limit ?? 50));

  const res = await apiFetch<{ items: AuditEntry[] }>(`/audit?${params.toString()}`);
  if (!res.success || !res.data) {
    return [];
  }
  return res.data.items ?? [];
};
