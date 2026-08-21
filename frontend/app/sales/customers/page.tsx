"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { customersConfig } from "@/services/crud/configs";

export default function CustomersPage() {
  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={customersConfig} />
    </div>
  );
}