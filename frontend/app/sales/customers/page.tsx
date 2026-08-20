"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { customersConfig } from "@/services/crud/configs";

export default function CustomersPage() {
  return <ResourceCrudPage config={customersConfig} />;
}