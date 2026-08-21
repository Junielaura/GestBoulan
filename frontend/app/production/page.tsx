"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { workCentersConfig, productionOrdersConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function ProductionPage() {
  const { allowed } = useRouteGuard({ permission: "production.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <Tabs defaultValue="orders">
      <TabsList className="w-full">
        <TabsTrigger value="orders">Ordres de fabrication</TabsTrigger>
        <TabsTrigger value="work-centers">Postes de travail</TabsTrigger>
      </TabsList>
      <TabsContent value="orders" className="mt-4">
        <ResourceCrudPage config={{ ...productionOrdersConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="work-centers" className="mt-4">
        <ResourceCrudPage config={{ ...workCentersConfig, embedded: true }} />
      </TabsContent>
    </Tabs>
    </div>
  );
}