"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { recipesConfig } from "@/services/crud/configs";

export default function RecipesPage() {
  return <ResourceCrudPage config={recipesConfig} />;
}