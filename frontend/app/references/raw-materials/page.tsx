"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { rawMaterialsConfig } from "@/services/crud/referenceConfigs";

export default function RawMaterialsPage() {
  const { allowed } = useRouteGuard({ permission: "raw_material.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={rawMaterialsConfig} />
    </div>
  );
}