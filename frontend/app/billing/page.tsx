"use client";

import { useCallback, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { billingApi, Invoice } from "@/services/api/billingApi";
import { formatCurrency, formatDate } from "@/lib/format";

export default function BillingPage() {
  const { allowed } = useRouteGuard({ permission: "invoice.read" });

  const fetcher = useCallback(() => billingApi.getInvoices({ page: 1, limit: 100 }), []);
  const { data: invoices, loading, error } = useApiList<Invoice>(fetcher);

  const [tabs, setTabs] = useState<"invoices" | "credit_notes">("invoices");

  if (!allowed) return null;

  const columns: DataTableColumn<Invoice>[] = [
    { key: "reference", header: "N°", accessor: (i) => <span className="font-mono text-xs">{i.reference}</span> },
    { key: "invoice_type", header: "Type", accessor: (i) => i.invoice_type },
    { key: "issue_date", header: "Date", accessor: (i) => (i.issue_date ? formatDate(i.issue_date, "short") : "—") },
    { key: "total_amount", header: "Total TTC", accessor: (i) => formatCurrency(i.total_amount) },
    {
      key: "status",
      header: "Statut",
      accessor: (i) => <StatusBadge status={i.status} />,
    },
  ];

  return (
    <AppShell>
      <PageHeader title="Facturation" description="Factures, avoirs et paiements" />
      <div className="mb-4 flex gap-1 rounded-lg border border-border bg-card p-1">
        {(["invoices", "credit_notes"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setTabs(tab)}
            className={`flex-1 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              tabs === tab ? "bg-brand text-white" : "text-muted-foreground hover:bg-muted"
            }`}
          >
            {tab === "invoices" ? "Factures" : "Avoirs"}
          </button>
        ))}
      </div>
      {tabs === "invoices" && <DataTable columns={columns} data={invoices} loading={loading} error={error} />}
      {tabs === "credit_notes" && <CreditNotesTab />}
    </AppShell>
  );
}

function CreditNotesTab() {
  const fetcher = useCallback(() => billingApi.getCreditNotes(), []);
  const { data: notes, loading, error } = useApiList(fetcher);

  const columns: DataTableColumn<{
    id: number;
    reference: string;
    invoice_id: number;
    amount: number;
    issue_date: string | null;
    reason: string | null;
  }>[] = [
    { key: "reference", header: "N°", accessor: (n) => <span className="font-mono text-xs">{n.reference}</span> },
    { key: "invoice_id", header: "Facture", accessor: (n) => `#${n.invoice_id}` },
    { key: "amount", header: "Montant", accessor: (n) => formatCurrency(n.amount) },
    { key: "issue_date", header: "Date", accessor: (n) => (n.issue_date ? formatDate(n.issue_date, "short") : "—") },
    { key: "reason", header: "Motif", accessor: (n) => n.reason || "—" },
  ];

  return <DataTable columns={columns} data={notes} loading={loading} error={error} />;
}