"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn, type DataTableRowAction } from "@/components/shared/DataTable";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { accountingApi, type Account, type JournalEntry, type TrialBalanceItem } from "@/services/api/accountingApi";
import { formatCurrency, formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/shared/StatusBadge";

interface ReverseResult {
  success: boolean;
  code?: string;
  error?: string;
  data?: JournalEntry;
}

export default function AccountingPage() {
  const { allowed } = useRouteGuard({ permission: "accounting.read" });

  const fetchAccounts = useCallback(() => accountingApi.getAccounts(), []);
  const { data: accounts, loading: accountsLoading, error: accountsError } = useApiList<Account>(fetchAccounts);

  const [journalEntries, setJournalEntries] = useState<JournalEntry[]>([]);
  const [entriesLoading, setEntriesLoading] = useState(true);
  const [entriesError, setEntriesError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setEntriesLoading(true);
      try {
        const res = await accountingApi.getJournalEntries({ page: 1, limit: 100 });
        setJournalEntries(res.items ?? []);
      } catch (err) {
        setEntriesError(err instanceof Error ? err.message : "Erreur de chargement");
      } finally {
        setEntriesLoading(false);
      }
    }
    void load();
  }, []);

  const [tabs, setTabs] = useState<"accounts" | "trial" | "writings">("accounts");
  const [reverseStatus, setReverseStatus] = useState<ReverseResult | null>(null);

  const onReverse = useCallback(async (entryId: number) => {
    const res = await accountingApi.reverseJournalEntry(entryId);
    if (res.success && res.data) {
      setReverseStatus({ success: true, data: res.data });
      // Refetch journal entries
      async function load() {
        setEntriesLoading(true);
        try {
          const r = await accountingApi.getJournalEntries({ page: 1, limit: 100 });
          setJournalEntries(r.items ?? []);
        } catch (err) {
          setEntriesError(err instanceof Error ? err.message : "Erreur de chargement");
        } finally {
          setEntriesLoading(false);
        }
      }
      void load();
    } else {
      setReverseStatus({ success: false, code: res.code, error: res.error || "Erreur" });
    }
  }, []);

  const reverseAction: DataTableRowAction<JournalEntry> = {
    label: "Contre-passer",
    kind: "default",
    visible: (row: JournalEntry) => row.status === "postee",
    onClick: (row: JournalEntry) => onReverse(row.id),
  };

  if (!allowed) return null;

  const accountColumns: DataTableColumn<Account>[] = [
    { key: "code", header: "Compte", accessor: (a) => <span className="font-mono text-xs">{a.code}</span> },
    { key: "name", header: "Libellé", accessor: (a) => <span className="font-medium">{a.name}</span> },
    { key: "account_type", header: "Type", accessor: (a) => a.account_type },
  ];

  const writingsColumns: DataTableColumn<JournalEntry>[] = [
    { key: "entry_number", header: "N°", accessor: (e) => <span className="font-mono text-xs">{e.entry_number}</span> },
    { key: "journal_code", header: "Journal", accessor: (e) => e.journal_code || "—" },
    { key: "entry_date", header: "Date", accessor: (e) => formatDate(e.entry_date, "short") },
    { key: "status", header: "Statut", accessor: (e) => <StatusBadge status={e.status} /> },
    { key: "total_debit", header: "Débit", accessor: (e) => formatCurrency(e.total_debit) },
    { key: "total_credit", header: "Crédit", accessor: (e) => formatCurrency(e.total_credit) },
  ];

  return (
    <AppShell>
      <PageHeader title="Comptabilité" description="Plan comptable, journal, trésorerie et rapports" />
      <div className="mb-4 flex gap-1 rounded-lg border border-border bg-card p-1">
        {(["accounts", "trial", "writings"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setTabs(tab)}
            className={`flex-1 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              tabs === tab ? "bg-brand text-white" : "text-muted-foreground hover:bg-muted"
            }`}
          >
            {tab === "accounts" ? "Plan comptable" : tab === "trial" ? "Balance" : "Écritures"}
          </button>
        ))}
      </div>
      {tabs === "accounts" && (
        <DataTable columns={accountColumns} data={accounts} loading={accountsLoading} error={accountsError} />
      )}
      {tabs === "trial" && <TrialBalanceTab />}
      {tabs === "writings" && (
        <DataTable
          columns={writingsColumns}
          data={journalEntries ?? []}
          loading={entriesLoading || accountsLoading}
          error={entriesError || accountsError}
          rowActions={reverseAction ? [reverseAction] : undefined}
        />
      )}
{reverseStatus && (
        <div
          role="status"
          className={`mt-4 rounded-lg border-2 p-4 text-sm ${
            reverseStatus.success
              ? "border-success bg-success/5 text-success"
              : "border-destructive bg-destructive/5 text-destructive"
          }`}
        >
          {reverseStatus.success
            ? `Écriture contre-passée : ${reverseStatus.data?.entry_number}`
            : (
              <>
                {reverseStatus.code && <span className="mr-2 font-semibold">{reverseStatus.code}</span>}
                <span>{reverseStatus.error}</span>
              </>
            )}
        </div>
      )}
    </AppShell>
  );
}

function TrialBalanceTab() {
  const fetcher = useCallback(() => accountingApi.getTrialBalance(), []);
  const { data: items, loading, error } = useApiList<TrialBalanceItem>(fetcher);

  const columns: DataTableColumn<TrialBalanceItem>[] = [
    { key: "code", header: "Compte", accessor: (t) => (t.code ? <span className="font-mono text-xs">{t.code}</span> : <strong>{t.name}</strong>) },
    { key: "name", header: "Libellé", accessor: (t) => t.name },
    { key: "total_debit", header: "Débit", accessor: (t) => formatCurrency(t.total_debit) },
    { key: "total_credit", header: "Crédit", accessor: (t) => formatCurrency(t.total_credit) },
    { key: "balance", header: "Solde", accessor: (t) => formatCurrency(t.balance) },
  ];

  return <DataTable columns={columns} data={items} loading={loading} error={error} />;
}