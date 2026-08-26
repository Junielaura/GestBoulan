"use client";

import { useState } from "react";
import { Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { traceabilityApi } from "@/services/api/traceabilityApi";
import { EmptyState } from "@/components/shared/EmptyState";

type TraceNodeData = {
  batch?: { id?: number; reference?: string; is_finished?: boolean };
  production_orders?: Array<{ id?: number; reference?: string }>;
  components?: TraceNodeData[];
  quantity_used?: number;
  production_order_id?: number;
  supplier?: { name?: string } | null;
  upstream?: TraceNodeData | null;
};

function TraceNode({ node, depth = 0 }: { node: TraceNodeData; depth?: number }) {
  const batch = node.batch;
  return (
    <div
      className="rounded-lg border border-border bg-card p-4"
      style={{ marginLeft: depth > 0 ? "1rem" : 0 }}
    >
      <div className="flex items-baseline justify-between gap-2">
        <p className="text-sm font-medium text-foreground">
          Lot {batch?.reference ?? batch?.id ?? "?"}
          {batch?.is_finished ? " (produit fini)" : " (matière)"}
        </p>
        {node.quantity_used != null && (
          <span className="text-xs text-muted-foreground">
            quantité utilisée : {node.quantity_used}
          </span>
        )}
      </div>

      {node.production_orders && node.production_orders.length > 0 && (
        <p className="mt-1 text-xs text-muted-foreground">
          Ordres de fabrication :{" "}
          {node.production_orders.map((o) => o.reference ?? o.id).join(", ")}
        </p>
      )}

      {node.supplier?.name && (
        <p className="mt-1 text-xs text-muted-foreground">Fournisseur : {node.supplier.name}</p>
      )}

      {node.components && node.components.length > 0 && (
        <div className="mt-3 space-y-2 border-l border-border pl-3">
          {node.components.map((c, i) => (
            <TraceNode key={i} node={c} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function TraceabilityPage() {
  const { allowed } = useRouteGuard({ permission: "traceability.read" });
  const [batchId, setBatchId] = useState("");
  const [result, setResult] = useState<TraceNodeData | null>(null);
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
      setResult(upstream as TraceNodeData);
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
        <TraceNode node={result} />
      )}
    </AppShell>
  );
}