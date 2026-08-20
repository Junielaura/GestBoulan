"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { suppliersConfig, purchaseOrdersConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function PurchasesPage() {
  return (
    <Tabs defaultValue="orders">
      <TabsList className="w-full">
        <TabsTrigger value="orders">Commandes fournisseurs</TabsTrigger>
        <TabsTrigger value="suppliers">Fournisseurs</TabsTrigger>
      </TabsList>
      <TabsContent value="orders" className="mt-4">
        <ResourceCrudPage config={{ ...purchaseOrdersConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="suppliers" className="mt-4">
        <ResourceCrudPage config={{ ...suppliersConfig, embedded: true }} />
      </TabsContent>
    </Tabs>
  );
}