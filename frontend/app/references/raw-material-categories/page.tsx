"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { rawMaterialCategoriesConfig } from "@/services/crud/referenceConfigs";

export default function RawMaterialCategoriesPage() {
  return <ResourceCrudPage config={rawMaterialCategoriesConfig} />;
}