"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { paymentMethodsConfig, invoicesConfig, creditNotesConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function BillingPage() {
  const { allowed } = useRouteGuard({ permission: "invoice.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <Tabs defaultValue="invoices">
      <TabsList className="w-full">
        <TabsTrigger value="invoices">Factures</TabsTrigger>
        <TabsTrigger value="credit-notes">Avoirs</TabsTrigger>
        <TabsTrigger value="payment-methods">Moyens de paiement</TabsTrigger>
      </TabsList>
      <TabsContent value="invoices" className="mt-4">
        <ResourceCrudPage config={{ ...invoicesConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="credit-notes" className="mt-4">
        <ResourceCrudPage config={{ ...creditNotesConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="payment-methods" className="mt-4">
        <ResourceCrudPage config={{ ...paymentMethodsConfig, embedded: true }} />
      </TabsContent>
    </Tabs>
    </div>
  );
}