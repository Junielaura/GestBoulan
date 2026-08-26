"use client";

import { useEffect, useState } from "react";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import {
  accountingApi,
  TrialBalanceItem,
  BalanceSheetItem,
  IncomeStatementItem,
} from "@/services/api/accountingApi";

type ReportRow = {
  code?: string;
  name?: string;
  account_name?: string;
  total_debit?: number;
  total_credit?: number;
  balance?: number;
  amount?: number;
  type?: "asset" | "liability" | "equity" | "revenue" | "expense";
};

export default function ReportsPage() {
  const { allowed } = useRouteGuard({ permission: "report.read" });
  const [loading, setLoading] = useState(true);
  const [trialBalance, setTrialBalance] = useState<ReportRow[]>([]);
  const [balanceSheet, setBalanceSheet] = useState<ReportRow[]>([]);
  const [incomeStatement, setIncomeStatement] = useState<ReportRow[]>([]);

  useEffect(() => {
    if (!allowed) return;

    Promise.all([
      accountingApi.getTrialBalance().catch(() => []),
      accountingApi.getBalanceSheet().catch(() => []),
      accountingApi.getIncomeStatement().catch(() => []),
    ]).then(([tb, bs, is]) => {
      setTrialBalance((tb as ReportRow[]) || []);
      setBalanceSheet((bs as ReportRow[]) || []);
      setIncomeStatement((is as ReportRow[]) || []);
      setLoading(false);
    });
  }, [allowed]);

  if (!allowed) return null;
  if (loading) return <div className="p-4">Chargement...</div>;

  return (
    <div className="space-y-6 p-4">
      <BackToHomeButton />
      <h1 className="text-2xl font-bold">Rapports & Pilotage</h1>

      <section>
        <h2 className="text-lg font-semibold">Bilan d'Essai</h2>
        <p className="text-sm text-muted-foreground">Plan comptable et soldes</p>
      </section>

      <section>
        <h2 className="text-lg font-semibold">État des Exécutions</h2>
        <p className="text-sm text-muted-foreground">Revenus et charges</p>
      </section>

      <section>
        <h2 className="text-lg font-semibold">Bilan Comptable</h2>
        <p className="text-sm text-muted-foreground">Actif, Passif, Capitaux propres</p>
      </section>
    </div>
  );
}
