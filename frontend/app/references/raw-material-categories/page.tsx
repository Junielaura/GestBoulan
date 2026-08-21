"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { rawMaterialCategoriesConfig } from "@/services/crud/referenceConfigs";

export default function RawMaterialCategoriesPage() {
  const { allowed } = useRouteGuard({ permission: "raw_material_category.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={rawMaterialCategoriesConfig} />
    </div>
  );
}