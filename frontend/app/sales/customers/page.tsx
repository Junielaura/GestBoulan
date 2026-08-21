"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { customersConfig } from "@/services/crud/configs";

export default function CustomersPage() {
  const { allowed } = useRouteGuard({ permission: "sales.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={customersConfig} />
    </div>
  );
}