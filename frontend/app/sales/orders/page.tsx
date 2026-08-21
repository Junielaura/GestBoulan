"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { salesOrdersConfig } from "@/services/crud/configs";

export default function SalesOrdersPage() {
  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={salesOrdersConfig} />
    </div>
  );
}