"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { BackToHomeButton } from "@/components/shared/BackToHomeButton";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { usersConfig, rolesConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function SettingsPage() {
  const { allowed } = useRouteGuard({ permission: "settings.update" });
  if (!allowed) return null;

  return (
    <div className="space-y-4">
      <BackToHomeButton />
      <Tabs defaultValue="users">
      <TabsList className="w-full">
        <TabsTrigger value="users">Utilisateurs</TabsTrigger>
        <TabsTrigger value="roles">Rôles</TabsTrigger>
      </TabsList>
      <TabsContent value="users" className="mt-4">
        <ResourceCrudPage config={{ ...usersConfig, embedded: true }} />
      </TabsContent>
      <TabsContent value="roles" className="mt-4">
        <ResourceCrudPage config={{ ...rolesConfig, embedded: true }} />
      </TabsContent>
    </Tabs>
    </div>
  );
}