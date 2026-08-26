"use client";

import { CrudResourceConfig } from "@/services/crud/types";

export interface User {
  [key: string]: unknown;

  id: number;
  username: string;
  email: string;
  full_name: string;
  is_active: boolean;
  roles: string[];
  permissions: string[];
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

export const usersConfig: CrudResourceConfig<User> = {
  resource: "users",
  tag: "User",
  title: "Utilisateurs",
  description: "Gestion des utilisateurs",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h18a7 7 0 00-7-7z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "username", header: "Nom d'utilisateur", className: "font-mono text-xs" },
    { key: "full_name", header: "Nom complet" },
    { key: "email", header: "Email" },
    { key: "roles", header: "Rôles", accessor: (u) => u.roles.join(", ") },
    { key: "is_active", header: "Statut", type: "status" },
  ],
  labels: {
    create: "Nouvel utilisateur",
    edit: "Modifier l'utilisateur",
    archive: "Désactiver",
    reactivate: "Réactiver",
  },
  perms: {
    read: "user.read",
    create: "user.create",
    update: "user.update",
    archive: "user.deactivate",
  },
  searchPlaceholder: "Rechercher un utilisateur…",
  schema: {
    create: {
      defaultValues: () => ({
        username: "",
        email: "",
        full_name: "",
        password: "",
        role_codes: [],
      }),
      fields: [
        { name: "username", label: "Nom d'utilisateur", kind: "text", required: true },
        { name: "email", label: "Email", kind: "text", required: true },
        { name: "full_name", label: "Nom complet", kind: "text", required: true },
        { name: "password", label: "Mot de passe", kind: "text", required: true, placeholder: "••••••••" },
        { name: "role_codes", label: "Rôles", kind: "select", required: true, reference: { source: "roles", labelKey: "label", valueKey: "code" } },
      ],
    },
    update: {
      getValues: (row) => row as unknown as User,
      fields: [
        { name: "username", label: "Nom d'utilisateur", kind: "text", required: true },
        { name: "email", label: "Email", kind: "text", required: true },
        { name: "full_name", label: "Nom complet", kind: "text", required: true },
        { name: "role_codes", label: "Rôles", kind: "select", required: true, reference: { source: "roles", labelKey: "label", valueKey: "code" } },
      ],
    },
  },
  childCreateActions: [
    {
      path: "roles",
      label: "Attribuer rôles",
      perm: "user.roles",
      dialogTitle: "Attribuer des rôles",
      fields: [
        { name: "role_codes", label: "Rôles", kind: "select", required: true, reference: { source: "roles", labelKey: "label", valueKey: "code" } },
      ],
      defaultValues: () => ({ role_codes: [] }),
    },
  ],
  workflowActions: [
    { action: "deactivate", label: "Désactiver", kind: "destructive", perm: "user.deactivate", visible: (row) => row.is_active, confirm: { title: "Désactiver l'utilisateur", description: "Confirmer la désactivation ?", confirmText: "Désactiver", destructive: true } },
    { action: "activate", label: "Activer", kind: "default", perm: "user.activate", visible: (row) => !row.is_active, confirm: { title: "Activer l'utilisateur", description: "Confirmer l'activation ?", confirmText: "Activer" } },
  ],
  rowClick: true,
};

export interface Role {
  [key: string]: unknown;

  id: number;
  code: string;
  label: string;
  description: string | null;
  permissions: string[];
  created_at: string;
  updated_at: string;
}

export const rolesConfig: CrudResourceConfig<Role> = {
  resource: "roles",
  tag: "Role",
  title: "Rôles",
  description: "Rôles et permissions",
  icon: <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" /></svg>,
  actionsPlacement: "header",
  columns: [
    { key: "code", header: "Code", className: "font-mono text-xs" },
    { key: "label", header: "Libellé" },
    { key: "description", header: "Description" },
    { key: "permissions", header: "Permissions", accessor: (r) => r.permissions.join(", ") },
  ],
  labels: {
    create: "Nouveau rôle",
    edit: "Modifier le rôle",
    archive: "Archiver le rôle",
    reactivate: "Réactiver le rôle",
  },
  perms: {
    read: "role.read",
    create: "role.create",
    update: "role.update",
    archive: "role.delete",
  },
  searchPlaceholder: "Rechercher un rôle…",
  schema: {
    create: {
      defaultValues: () => ({
        code: "",
        label: "",
        description: "",
        permissions: [],
      }),
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
        { name: "permissions", label: "Permissions", kind: "select", reference: { source: "permissions", labelKey: "label", valueKey: "code" } },
      ],
    },
    update: {
      getValues: (row) => row as unknown as Role,
      fields: [
        { name: "code", label: "Code", kind: "text", required: true },
        { name: "label", label: "Libellé", kind: "text", required: true },
        { name: "description", label: "Description", kind: "textarea" },
        { name: "permissions", label: "Permissions", kind: "select", reference: { source: "permissions", labelKey: "label", valueKey: "code" } },
      ],
    },
  },
  listAdapter: (data: unknown) => {
    const items = data as Role[];
    return { items, total: items.length, page: 1, limit: items.length };
  },
  archiveable: false,
  editable: true,
};