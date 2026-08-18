"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { unitsConfig } from "@/services/crud/referenceConfigs";

export default function UnitsPage() {
  return <ResourceCrudPage config={unitsConfig} />;
}