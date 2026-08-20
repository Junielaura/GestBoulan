"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { salesOrdersConfig } from "@/services/crud/configs";

export default function SalesOrdersPage() {
  return <ResourceCrudPage config={salesOrdersConfig} />;
}