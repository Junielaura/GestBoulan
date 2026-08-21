"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { accountsConfig, fiscalYearsConfig, accountingPeriodsConfig, journalEntriesConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function AccountingPage() {
  const { allowed } = useRouteGuard({ permission: "accounting.read" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <Tabs defaultValue="accounts">
      <TabsList className="w-full">
        <TabsTrigger value="accounts">Plan comptable</TabsTrigger>
        <TabsTrigger value="entries">Écritures</TabsTrigger>
        <TabsTrigger value="periods">Exercices & périodes</TabsTrigger>
      </TabsList>
      <TabsContent value="accounts" className="mt-4">
        <ResourceCrudPage config={{ ...accountsConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="entries" className="mt-4">
        <ResourceCrudPage config={{ ...journalEntriesConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="periods" className="mt-4">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <h3 className="mb-2 font-medium">Exercices</h3>
            <ResourceCrudPage config={{ ...fiscalYearsConfig, embedded: true }} />
          </div>
          <div>
            <h3 className="mb-2 font-medium">Périodes</h3>
            <ResourceCrudPage config={{ ...accountingPeriodsConfig, embedded: true }} />
          </div>
        </div>
      </TabsContent>
    </Tabs>
    </div>
  );
}