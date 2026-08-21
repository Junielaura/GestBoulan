"use client";

import { useState } from "react";
import { Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { traceabilityApi } from "@/services/api/traceabilityApi";
import { EmptyState } from "@/components/shared/EmptyState";

export default function TraceabilityPage() {
  const { allowed } = useRouteGuard({ permission: "traceability.read" });
  const [batchId, setBatchId] = useState("");
  const [result, setResult] = useState<unknown[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!allowed) return null;

  const handleSearch = async () => {
    const id = Number(batchId);
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const upstream = await traceabilityApi.getUpstream(id);
      setResult(upstream);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de chargement");
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <BackToHomeButton />
      <PageHeader
        title="Traçabilité"
        description="Historique des lots et mouvements — de la matière au produit fini"
      />

      <div className="mb-6 flex gap-2">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            type="number"
            value={batchId}
            onChange={(e) => setBatchId(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            placeholder="ID du lot (ex. 12)"
            className="w-full rounded-md border border-input bg-card py-2 pl-9 pr-3 text-sm placeholder:text-muted-foreground focus:border-brand focus:outline-none focus:ring-1 focus:ring-brand"
          />
        </div>
        <button
          type="button"
          onClick={handleSearch}
          disabled={loading || !batchId}
          className="rounded-md bg-brand px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-brand-hover disabled:opacity-50"
        >
          {loading ? "Chargement..." : "Tracer"}
        </button>
      </div>

      {error && <p className="mb-4 text-sm text-destructive">{error}</p>}

      {result === null ? (
        <EmptyState
          title="Recherchez un lot"
          description="Saisissez l'identifiant d'un lot pour remonter sa chaîne d'approvisionnement."
        />
      ) : (
        <pre className="overflow-x-auto rounded-lg border border-border bg-card p-4 text-xs text-foreground">
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </AppShell>
  );
}