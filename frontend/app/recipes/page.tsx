"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { recipesConfig } from "@/services/crud/configs";

export default function RecipesPage() {
  const { allowed } = useRouteGuard({ permission: "recipe.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <ResourceCrudPage config={recipesConfig} />
    </div>
  );
}