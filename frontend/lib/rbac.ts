// RBAC (Role-Based Access Control) pour le frontend GestBoulan
// Source unique de vérité des permissions (corrige l'audit M8 : code mort + typage large).
// Toutes les permissions réellement utilisées dans Sidebar.tsx, useRouteGuard et
// services/crud/configs/* sont listées ici en union TypeScript EXHAUSTIVE.

export type Permission =
  | "accounting.cancel"
  | "accounting.close_period"
  | "accounting.create"
  | "accounting.delete"
  | "accounting.read"
  | "accounting.reverse"
  | "accounting.update"
  | "accounting.validate"
  | "credit_note.create"
  | "credit_note.delete"
  | "credit_note.read"
  | "credit_note.update"
  | "customer.create"
  | "customer.delete"
  | "customer.read"
  | "customer.reactivate"
  | "customer.update"
  | "dashboard.read"
  | "delivery.create"
  | "delivery.read"
  | "delivery.validate"
  | "invoice.cancel"
  | "invoice.create"
  | "invoice.issue"
  | "invoice.read"
  | "invoice.update"
  | "inventory.read"
  | "payment.create"
  | "payment.delete"
  | "payment.read"
  | "payment.update"
  | "product.read"
  | "product_category.create"
  | "product_category.delete"
  | "product_category.read"
  | "product_category.update"
  | "production.cancel"
  | "production.complete"
  | "production.create"
  | "production.delete"
  | "production.losses"
  | "production.plan"
  | "production.read"
  | "production.release"
  | "production.start"
  | "production.to_quality"
  | "production.update"
  | "production.validate"
  | "purchase.cancel"
  | "purchase.create"
  | "purchase.read"
  | "purchase.send"
  | "purchase.update"
  | "purchase.validate"
  | "quality.block"
  | "quality.control.create"
  | "quality.control.delete"
  | "quality.control.finalize"
  | "quality.control.read"
  | "quality.control.update"
  | "quality.criterion.read"
  | "quality.create"
  | "quality.read"
  | "quality.update"
  | "raw_material.read"
  | "raw_material_category.create"
  | "raw_material_category.delete"
  | "raw_material_category.read"
  | "raw_material_category.update"
  | "recipe.create"
  | "recipe.delete"
  | "recipe.publish"
  | "recipe.read"
  | "recipe.update"
  | "recipe.version"
  | "report.read"
  | "role.create"
  | "role.delete"
  | "role.read"
  | "role.update"
  | "sales.cancel"
  | "sales.create"
  | "sales.prepare"
  | "sales.read"
  | "sales.ready"
  | "sales.reserve"
  | "sales.ship"
  | "sales.update"
  | "sales.validate"
  | "settings.theme"
  | "settings.update"
  | "stock.adjust"
  | "stock.inventory"
  | "stock.location"
  | "stock.read"
  | "supplier.create"
  | "supplier.delete"
  | "supplier.read"
  | "supplier.update"
  | "traceability.read"
  | "unit.create"
  | "unit.delete"
  | "unit.read"
  | "unit.update"
  | "user.activate"
  | "user.create"
  | "user.deactivate"
  | "user.read"
  | "user.roles"
  | "user.update";

export type Role =
  | "ADMINISTRATEUR"
  | "DIRECTEUR"
  | "COMPTABLE"
  | "COMMERCIAL"
  | "MAGASINIER"
  | "RESPONSABLE_PRODUCTION"
  | "RESPONSABLE_QUALITE"
  | "OPERATEUR";

/**
 * Vérifie si un rôle a une permission donnée
 * @param permission La permission à vérifier
 * @param role Le rôle de l'utilisateur
 * @returns true si l'utilisateur a la permission, false sinon
 */
export const hasPermission = (permission: Permission, role: Role): boolean => {
  const rolePermissions: Record<Role, Permission[]> = {
    ADMINISTRATEUR: [
      "accounting.read", "accounting.create", "accounting.validate", "accounting.close_period",
      "sales.read", "sales.create", "sales.validate",
      "delivery.read", "delivery.create", "delivery.validate",
      "purchase.read", "purchase.create", "purchase.validate",
      "inventory.read", "stock.adjust",
      "quality.read", "quality.create", "quality.update", "quality.block", "quality.criterion.read",
      "report.read", "dashboard.read",
      "product.read", "raw_material.read", "production.read", "production.start",
      "customer.read", "supplier.read", "user.read", "role.read",
    ],
    DIRECTEUR: [
      "accounting.validate", "accounting.close_period",
      "sales.create", "sales.validate",
      "delivery.create", "delivery.validate",
      "purchase.create", "purchase.validate",
      "inventory.read", "stock.adjust",
      "quality.read", "quality.update", "quality.block", "quality.criterion.read",
      "report.read", "dashboard.read",
      "product.read", "raw_material.read", "production.read", "production.start",
      "customer.read", "supplier.read",
    ],
    COMPTABLE: [
      "accounting.read", "accounting.create", "accounting.validate", "accounting.close_period",
      "report.read", "dashboard.read",
    ],
    COMMERCIAL: [
      "sales.read", "sales.create", "sales.validate",
      "delivery.read", "delivery.create",
      "product.read", "customer.read",
      "report.read", "dashboard.read",
    ],
    MAGASINIER: [
      "inventory.read", "stock.adjust", "stock.read", "stock.inventory", "stock.location",
      "product.read", "raw_material.read",
      "report.read", "dashboard.read",
    ],
    RESPONSABLE_PRODUCTION: [
      "product.read", "raw_material.read",
      "purchase.read", "purchase.create", "purchase.validate",
      "production.read", "production.start", "production.plan", "production.release",
      "production.complete", "production.to_quality", "production.losses", "production.validate",
      "quality.read", "quality.criterion.read",
      "report.read", "dashboard.read",
    ],
    RESPONSABLE_QUALITE: [
      "quality.read", "quality.create", "quality.update",
      "quality.block", "quality.criterion.read", "quality.control.read",
      "quality.control.create", "quality.control.update", "quality.control.delete", "quality.control.finalize",
      "report.read", "dashboard.read",
    ],
    OPERATEUR: [
      "product.read", "raw_material.read",
      "production.read", "production.start",
      "quality.read",
      "report.read", "dashboard.read",
    ],
  };

  const permissionsList = rolePermissions[role] || [];
  return permissionsList.includes(permission);
};

/**
 * Hook personnalisé pour vérifier les permissions
 * @param permission La permission à vérifier
 * @returns Une fonction qui prend le rôle et retourne boolean
 */
export const useHasPermission = (permission: Permission) => {
  return (role: Role): boolean => hasPermission(permission, role);
};

/**
 * Vérifie si l'utilisateur a toutes les permissions spécifiées
 * @param permissions Tableau des permissions à vérifier
 * @param role Le rôle de l'utilisateur
 * @returns true si l'utilisateur a toutes les permissions, false sinon
 */
export const hasAllPermissions = (permissions: Permission[], role: Role): boolean => {
  return permissions.every((perm) => hasPermission(perm, role));
};
