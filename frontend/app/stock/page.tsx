"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { stockLocationsConfig, stockAdjustmentsConfig, inventoriesConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function StockPage() {
  const { allowed } = useRouteGuard({ permission: "stock.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <Tabs defaultValue="locations">
      <TabsList className="w-full">
        <TabsTrigger value="locations">Emplacements</TabsTrigger>
        <TabsTrigger value="adjustments">Ajustements</TabsTrigger>
        <TabsTrigger value="inventories">Inventaires</TabsTrigger>
      </TabsList>
      <TabsContent value="locations" className="mt-4">
        <ResourceCrudPage config={{ ...stockLocationsConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="adjustments" className="mt-4">
        <ResourceCrudPage config={{ ...stockAdjustmentsConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="inventories" className="mt-4">
        <ResourceCrudPage config={{ ...inventoriesConfig, embedded: true }} />
      </TabsContent>
    </Tabs>
    </div>
  );
}