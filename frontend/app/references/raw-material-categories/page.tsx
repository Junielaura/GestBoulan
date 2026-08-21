"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { rawMaterialCategoriesConfig } from "@/services/crud/referenceConfigs";

export default function RawMaterialCategoriesPage() {
  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={rawMaterialCategoriesConfig} />
    </div>
  );
}