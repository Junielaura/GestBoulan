"use client";

import { useCallback } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { salesApi, Customer } from "@/services/api/salesApi";

export default function CustomersPage() {
  const { allowed } = useRouteGuard({ permission: "customer.read" });

  const fetcher = useCallback(() => salesApi.getCustomers({ page: 1, limit: 100 }), []);
  const { data: customers, loading, error } = useApiList<Customer>(fetcher);

  if (!allowed) return null;

  const columns: DataTableColumn<Customer>[] = [
    { key: "code", header: "Code", accessor: (c) => <span className="font-mono text-xs">{c.code}</span> },
    { key: "name", header: "Nom", accessor: (c) => <span className="font-medium">{c.name}</span> },
    { key: "customer_type", header: "Type", accessor: (c) => c.customer_type },
    { key: "email", header: "Email", accessor: (c) => c.email || "—" },
    { key: "phone", header: "Téléphone", accessor: (c) => c.phone || "—" },
    {
      key: "status",
      header: "Statut",
      accessor: (c) => <StatusBadge status={c.status} />,
    },
  ];

  return (
    <AppShell>
      <PageHeader
        title="Clients"
        description="Gestion du portefeuille clients"
      />
      <DataTable columns={columns} data={customers} loading={loading} error={error} />
    </AppShell>
  );
}