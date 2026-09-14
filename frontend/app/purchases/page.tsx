"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { suppliersConfig, purchaseOrdersConfig, goodsReceiptsConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function PurchasesPage() {
  const { allowed } = useRouteGuard({ permission: "purchase.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <Tabs defaultValue="orders">
      <TabsList className="w-full">
        <TabsTrigger value="orders">Commandes fournisseurs</TabsTrigger>
        <TabsTrigger value="receipts">Réceptions</TabsTrigger>
        <TabsTrigger value="suppliers">Fournisseurs</TabsTrigger>
      </TabsList>
      <TabsContent value="orders" className="mt-4">
        <ResourceCrudPage config={{ ...purchaseOrdersConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="receipts" className="mt-4">
        <ResourceCrudPage config={{ ...goodsReceiptsConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="suppliers" className="mt-4">
        <ResourceCrudPage config={{ ...suppliersConfig, embedded: true }} />
      </TabsContent>
    </Tabs>
    </div>
  );
}