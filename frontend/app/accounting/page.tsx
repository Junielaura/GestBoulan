"use client";

import { useCallback, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { accountingApi, Account, TrialBalanceItem } from "@/services/api/accountingApi";
import { formatCurrency } from "@/lib/format";

export default function AccountingPage() {
  const { allowed } = useRouteGuard({ permission: "accounting.read" });

  const fetchAccounts = useCallback(() => accountingApi.getAccounts(), []);
  const { data: accounts, loading: accountsLoading, error: accountsError } = useApiList<Account>(fetchAccounts);

  const [tabs, setTabs] = useState<"accounts" | "trial">("accounts");

  if (!allowed) return null;

  const accountColumns: DataTableColumn<Account>[] = [
    { key: "code", header: "Compte", accessor: (a) => <span className="font-mono text-xs">{a.code}</span> },
    { key: "name", header: "Libellé", accessor: (a) => <span className="font-medium">{a.name}</span> },
    { key: "account_type", header: "Type", accessor: (a) => a.account_type },
  ];

  return (
    <AppShell>
      <PageHeader title="Comptabilité" description="Plan comptable, journal, trésorerie et rapports" />
      <div className="mb-4 flex gap-1 rounded-lg border border-border bg-card p-1">
        {(["accounts", "trial"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setTabs(tab)}
            className={`flex-1 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              tabs === tab ? "bg-brand text-white" : "text-muted-foreground hover:bg-muted"
            }`}
          >
            {tab === "accounts" ? "Plan comptable" : "Balance"}
          </button>
        ))}
      </div>
      {tabs === "accounts" && (
        <DataTable columns={accountColumns} data={accounts} loading={accountsLoading} error={accountsError} />
      )}
      {tabs === "trial" && <TrialBalanceTab />}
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