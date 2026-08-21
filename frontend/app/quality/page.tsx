"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { qualityCriteriaConfig, qualityControlsConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function QualityPage() {
  const { allowed } = useRouteGuard({ permission: "quality.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <Tabs defaultValue="criteria">
      <TabsList className="w-full">
        <TabsTrigger value="criteria">Critères</TabsTrigger>
        <TabsTrigger value="controls">Contrôles</TabsTrigger>
      </TabsList>
      <TabsContent value="criteria" className="mt-4">
        <ResourceCrudPage config={{ ...qualityCriteriaConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="controls" className="mt-4">
        <ResourceCrudPage config={{ ...qualityControlsConfig, embedded: true }} />
      </TabsContent>
    </Tabs>
    </div>
  );
}