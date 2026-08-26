"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { deliveriesConfig } from "@/services/crud/configs";

export default function DeliveriesPage() {
  const { allowed } = useRouteGuard({ permission: "delivery.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={deliveriesConfig} />
    </div>
  );
}