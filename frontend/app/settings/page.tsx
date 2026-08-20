"use client";

import { ResourceCrudPage } from "@/components/shared/ResourceCrudPage";
import { usersConfig, rolesConfig } from "@/services/crud/configs";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function SettingsPage() {
  return (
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
  );
}