"use client";

import { useCallback } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { qualityApi, QualityControl } from "@/services/api/qualityApi";

export default function QualityPage() {
  const { allowed } = useRouteGuard({ permission: "quality.control.read" });

  const fetcher = useCallback(() => qualityApi.getControls({ page: 1, limit: 100 }), []);
  const { data: controls, loading, error } = useApiList<QualityControl>(fetcher);

  if (!allowed) return null;

  const columns: DataTableColumn<QualityControl>[] = [
    { key: "reference", header: "Référence", accessor: (c) => <span className="font-mono text-xs">{c.reference}</span> },
    {
      key: "target_type",
      header: "Cible",
      accessor: (c) => (c.target_type === "BATCH" ? `Lot #${c.batch_id ?? "—"}` : `Commande #${c.order_id ?? "—"}`),
    },
    {
      key: "status",
      header: "Statut",
      accessor: (c) => <StatusBadge status={c.status} />,
    },
    {
      key: "overall_status",
      header: "Résultat",
      accessor: (c) => (c.overall_status ? <StatusBadge status={c.overall_status} /> : <span className="text-muted-foreground">—</span>),
    },
    {
      key: "results_count",
      header: "Contrôles",
      accessor: (c) => `${c.results.length} résultat${c.results.length > 1 ? "s" : ""}`,
    },
  ];

  return (
    <AppShell>
      <PageHeader
        title="Contrôles qualité"
        description="Suivi des contrôles, conformité des lots et des commandes"
      />
      <DataTable columns={columns} data={controls} loading={loading} error={error} />
    </AppShell>
  );
}