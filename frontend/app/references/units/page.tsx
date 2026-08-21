"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { unitsConfig } from "@/services/crud/referenceConfigs";

export default function UnitsPage() {
  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={unitsConfig} />
    </div>
  );
}