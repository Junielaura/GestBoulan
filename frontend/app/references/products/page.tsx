"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { productsConfig } from "@/services/crud/referenceConfigs";

export default function ProductsPage() {
  return <ResourceCrudPage config={productsConfig} />;
}