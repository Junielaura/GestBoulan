"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { productCategoriesConfig } from "@/services/crud/referenceConfigs";

export default function ProductCategoriesPage() {
  const { allowed } = useRouteGuard({ permission: "product_category.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={productCategoriesConfig} />
    </div>
  );
}