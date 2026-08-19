"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { billingApi, type Payment } from "@/services/api/billingApi";
import { formatCurrency, formatDate } from "@/lib/format";

interface PaymentsList {
  items: Payment[];
  total: number;
  page: number;
  limit: number;
}

export default function PaymentsPage() {
  const { allowed } = useRouteGuard({ permission: "payment.read" });

  const [data, setData] = useState<PaymentsList | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await billingApi.getPayments({ page: 1, limit: 100 });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de chargement");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  if (!allowed) return null;

  const columns: DataTableColumn<Payment>[] = [
    { key: "reference", header: "Référence", accessor: (p) => <code className="text-xs">{p.reference}</code> },
    { key: "invoice_id", header: "Facture n°", accessor: (p) => <span>{p.invoice_id}</span> },
    { key: "amount", header: "Montant", accessor: (p) => formatCurrency(p.amount) },
    { key: "payment_date", header: "Date", accessor: (p) => formatDate(p.payment_date, "short") },
    { key: "transaction_id", header: "Transaction", accessor: (p) => p.transaction_id || "—" },
  ];

  return (
    <AppShell>
      <PageHeader title="Paiements" description="Historique des paiements reçus et effectués" />
      <DataTable
        columns={columns}
        data={data?.items ?? []}
        loading={loading}
        error={error}
        page={data?.page}
        total={data?.total}
        limit={data?.limit ?? 100}
      />
    </AppShell>
  );
}
