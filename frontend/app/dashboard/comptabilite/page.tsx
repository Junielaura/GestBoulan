"use client";

import { useCallback } from "react";
import Link from "next/link";
import { BadgePercent, FileWarning, Folder, Wallet } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { accountingApi, type JournalEntry } from "@/services/api/accountingApi";
import { billingApi, type Invoice } from "@/services/api/billingApi";
import { formatCurrency } from "@/lib/format";

interface LettrageStats {
  total_lettrage: number;
  payed_invoices: number;
  pending_lettrage: number;
  total_unpaid: number;
}

export default function ComptabiliteDashboardPage() {
  const { allowed } = useRouteGuard({ permission: "accounting.read" });

  const fetchInvoices = useCallback(
    async () => (await billingApi.getInvoices({ page: 1, limit: 100 })).items as Invoice[],
    []
  );
  const fetchJournalEntries = useCallback(
    async () => (await accountingApi.getJournalEntries({ page: 1, limit: 50 })).items as JournalEntry[],
    []
  );
  const fetchLettrageStats = useCallback(async () => {
    const res = await billingApi.getLettrageStats({ page: 1, limit: 1 });
    const stats = (res as unknown as { items?: LettrageStats[] }).items?.[0];
    return [stats ?? { total_lettrage: 0, payed_invoices: 0, pending_lettrage: 0, total_unpaid: 0 }];
  }, []);

  const { data: invoices, loading: invoicesLoading, error: invoicesError } =
    useApiList<Invoice>(fetchInvoices);
  const { data: journalEntries, loading: journalLoading, error: journalError } =
    useApiList<JournalEntry>(fetchJournalEntries);
  const { data: lettrage, loading: lettrageLoading, error: lettrageError } =
    useApiList<LettrageStats>(fetchLettrageStats);

  if (!allowed) return null;

  const totalTva = invoices.reduce((sum, inv) => sum + (inv.tax_amount || 0), 0);
  const overdueInvoices = invoices.filter(
    (inv) => inv.due_date && new Date(inv.due_date) < new Date() && inv.status !== "paid"
  );
  const stats = lettrage[0] ?? { total_lettrage: 0, payed_invoices: 0, pending_lettrage: 0, total_unpaid: 0 };

  return (
    <AppShell>
      <PageHeader
        title="Dashboard Comptabilité"
        description="TVA, impayés, écrits comptables et lettrage"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="TVA collectée" value={formatCurrency(totalTva)} subtitle={`sur ${invoices.length} factures`} icon={<BadgePercent className="h-5 w-5" />} loading={invoicesLoading} error={invoicesError !== null} />
        <KpiCard title="Factures en retard" value={overdueInvoices.length} subtitle="impayées" icon={<FileWarning className="h-5 w-5" />} loading={invoicesLoading} error={invoicesError !== null} />
        <KpiCard title="Écrits comptables" value={journalEntries.length} subtitle="journal" icon={<Folder className="h-5 w-5" />} loading={journalLoading} error={journalError !== null} />
        <KpiCard title="Lettrage total" value={formatCurrency(stats.total_lettrage)} subtitle={`${stats.payed_invoices} payés / ${stats.pending_lettrage} en attente`} icon={<Wallet className="h-5 w-5" />} loading={lettrageLoading} error={lettrageError !== null} />
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-medium text-muted-foreground">Factures en retard</h2>
          <Link href="/billing" className="text-xs font-medium text-brand hover:underline">
            Voir tout
          </Link>
        </div>
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          {overdueInvoices.length === 0 ? (
            <p className="p-4 text-sm text-muted-foreground">Aucune facture en retard.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="p-3 font-medium">Référence</th>
                  <th className="p-3 font-medium">Échéance</th>
                  <th className="p-3 font-medium">Montant</th>
                </tr>
              </thead>
              <tbody>
                {overdueInvoices.slice(0, 5).map((inv) => (
                  <tr key={inv.id} className="border-b border-border last:border-0">
                    <td className="p-3 font-medium">{inv.reference}</td>
                    <td className="p-3 text-muted-foreground">
                      {inv.due_date ? new Date(inv.due_date).toLocaleDateString("fr-FR") : "—"}
                    </td>
                    <td className="p-3">{formatCurrency(inv.total_amount || 0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {stats.pending_lettrage > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">Alertes</h2>
          <div className="rounded-lg border border-yellow-500 bg-yellow-50/20 p-3">
            <p className="text-sm font-medium">Lettrage en attente</p>
            <p className="text-xs text-muted-foreground">{stats.pending_lettrage} paiements en attente de lettrage</p>
          </div>
        </div>
      )}
    </AppShell>
  );
}
