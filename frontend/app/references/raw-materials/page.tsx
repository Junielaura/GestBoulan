"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { rawMaterialsConfig } from "@/services/crud/referenceConfigs";

export default function RawMaterialsPage() {
  return <ResourceCrudPage config={rawMaterialsConfig} />;
}