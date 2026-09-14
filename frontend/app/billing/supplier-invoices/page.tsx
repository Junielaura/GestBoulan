"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { billingApi, type Invoice, type SupplierInvoiceCreatePayload } from "@/services/api/billingApi";
import { purchasingApi, type Supplier } from "@/services/api/purchasingApi";
import { formatCurrency, formatDate } from "@/lib/format";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import SupplierInvoiceForm from "@/components/billing/SupplierInvoiceForm";

export default function SupplierInvoicesPage() {
  const { allowed } = useRouteGuard({ permission: "invoice.read" });

  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState<boolean>(false);
  const [formLoading, setFormLoading] = useState<boolean>(false);

  const reload = useCallback(async () => {
    setError(null);
    try {
      const res = await billingApi.getInvoices({ page: 1, limit: 100 });
      setInvoices(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de chargement");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      try {
        const res = await billingApi.getInvoices({ page: 1, limit: 100 });
        if (!cancelled) setInvoices(res.items);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Erreur de chargement");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, [reload]);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      try {
        const res = await purchasingApi.getSuppliers({ page: 1, limit: 100 });
        if (!cancelled) setSuppliers(res);
      } catch {
        // fournisseurs indisponibles : le formulaire affichera une liste vide
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleFormClose = useCallback(() => {
    setFormOpen(false);
    setFormLoading(false);
    void reload();
  }, [reload]);

  const handleFormSubmit = useCallback(async (payload: SupplierInvoiceCreatePayload) => {
    setFormLoading(true);
    try {
      const res = await billingApi.createSupplierInvoice(payload);
      setInvoices((prev) => [res, ...prev]);
      setFormOpen(false);
    } catch {
      // erreur déjà affichée via apiFetch -> toast/message ; on garde le formulaire ouvert
    } finally {
      setFormLoading(false);
    }
  }, []);

  if (!allowed) return null;

  const columns: DataTableColumn<Invoice>[] = [
    { key: "reference", header: "N°", accessor: (i) => <span className="font-mono text-xs">{i.reference}</span> },
    { key: "invoice_type", header: "Type", accessor: (i) => i.invoice_type },
    { key: "issue_date", header: "Date", accessor: (i) => (i.issue_date ? formatDate(i.issue_date, "short") : "—") },
    { key: "total_amount", header: "Total TTC", accessor: (i) => formatCurrency(i.total_amount) },
    { key: "status", header: "Statut", accessor: (i) => <StatusBadge status={i.status} /> },
  ];

  return (
    <AppShell>
      <BackToHomeButton />
      <PageHeader title="Factures fournisseurs" description="Création et liste des factures fournisseurs" />
      <div className="mb-3 flex justify-end">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => setFormOpen(true)}
        >
          {formLoading ? "Création..." : "Nouvelle facture fournisseur"}
        </Button>
      </div>
      <DataTable
        columns={columns}
        data={invoices}
        loading={loading}
        error={error}
      />
      {formOpen && (
        <SupplierInvoiceForm
          suppliers={suppliers}
          onSubmit={handleFormSubmit}
          loading={formLoading}
          onClose={handleFormClose}
        />
      )}
    </AppShell>
  );
}