"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { productsConfig } from "@/services/crud/referenceConfigs";

export default function ProductsPage() {
  const { allowed } = useRouteGuard({ permission: "product.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={productsConfig} />
    </div>
  );
}