"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { productsConfig } from "@/services/crud/referenceConfigs";

export default function ProductsPage() {
  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={productsConfig} />
    </div>
  );
}