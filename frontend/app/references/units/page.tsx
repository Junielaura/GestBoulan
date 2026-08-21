"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { unitsConfig } from "@/services/crud/referenceConfigs";

export default function UnitsPage() {
  const { allowed } = useRouteGuard({ permission: "unit.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={unitsConfig} />
    </div>
  );
}