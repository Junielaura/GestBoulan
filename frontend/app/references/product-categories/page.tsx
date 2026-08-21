"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { productCategoriesConfig } from "@/services/crud/referenceConfigs";

export default function ProductCategoriesPage() {
  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={productCategoriesConfig} />
    </div>
  );
}