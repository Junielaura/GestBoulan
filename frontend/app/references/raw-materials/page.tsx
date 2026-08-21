"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { rawMaterialsConfig } from "@/services/crud/referenceConfigs";

export default function RawMaterialsPage() {
  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={rawMaterialsConfig} />
    </div>
  );
}