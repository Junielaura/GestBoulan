"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { productCategoriesConfig } from "@/services/crud/referenceConfigs";

export default function ProductCategoriesPage() {
  return <ResourceCrudPage config={productCategoriesConfig} />;
}