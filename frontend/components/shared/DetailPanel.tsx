"use client";

import React from "react";
import { History, User } from "lucide-react";

import { StatusBadge } from "@/components/shared/StatusBadge";
import { getAuditLogs, AuditEntry } from "@/lib/audit";
import { formatDate } from "@/lib/format";

const ACTION_LABELS: Record<string, string> = {
  create: "Création",
  update: "Modification",
  delete: "Archivage",
  reactivate: "Réactivation",
};

interface DetailPanelProps {
  open: boolean;
  onClose: () => void;
  title: string;
  module: string;
  entityId: number | string;
  fields: { label: string; value: React.ReactNode }[];
}

export function DetailPanel({ open, onClose, title, module, entityId, fields }: DetailPanelProps) {
  const [logs, setLogs] = React.useState<AuditEntry[]>([]);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    if (!open) return;
    let cancelled = false;
    getAuditLogs({ module, entity_id: entityId, limit: 50 }).then((items) => {
      if (cancelled) return;
      setLogs(items);
      setLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, [open, module, entityId]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
      <div className="flex h-[80vh] w-full max-w-2xl flex-col rounded-xl border border-border bg-card shadow-xl">
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
          <h2 className="font-display text-lg font-semibold text-foreground">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fermer"
            className="inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            ✕
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-5">
          <dl className="grid grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-2">
            {fields.map((field) => (
              <div key={field.label} className="space-y-1">
                <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  {field.label}
                </dt>
                <dd className="text-sm text-foreground">{field.value ?? "—"}</dd>
              </div>
            ))}
          </dl>

          <div className="mt-8">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <History className="h-4 w-4" />
              Historique
            </h3>
            {loading ? (
              <div className="h-24 animate-pulse rounded-lg border border-border bg-muted" />
            ) : logs.length === 0 ? (
              <p className="rounded-lg border border-border py-8 text-center text-sm text-muted-foreground">
                Aucune opération enregistrée pour cette fiche.
              </p>
            ) : (
              <ol className="space-y-3">
                {logs.map((log) => (
                  <li key={log.id} className="rounded-lg border border-border bg-muted/30 p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <StatusBadge status={log.action} />
                        <span className="text-sm font-medium text-foreground">
                          {ACTION_LABELS[log.action] ?? log.action}
                        </span>
                      </div>
                      <span className="text-xs text-muted-foreground">
                        {formatDate(log.timestamp)}
                      </span>
                    </div>
                    <div className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
                      <User className="h-3.5 w-3.5" />
                      {log.username ?? "Système"}
                      {log.ip_address ? ` · ${log.ip_address}` : ""}
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
