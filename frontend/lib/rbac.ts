// RBAC (Role-Based Access Control) pour le frontend GestBoulan
// Permissions string types pour compatibilité TypeScript

export type Permission = 
  | "accounting.read"
  | "accounting.create" 
  | "accounting.validate"
  | "accounting.close_period"
  | "sales.read"
  | "sales.create"
  | "sales.validate"
  | "delivery.read"
  | "delivery.create"
  | "delivery.validate"
  | "purchase.read"
  | "purchase.create"
  | "purchase.validate"
  | "inventory.read"
  | "stock.adjust"
  | "quality.read"
  | "quality.create"
  | "quality.update"
  | "quality.block"
  | "quality.criterion.read"
  | "report.read"
  | "dashboard.read"
  | "product.read"
  | "raw_material.read"
  | "production.read"
  | "production.start"
  | "customer.read"
  | "supplier.read";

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
  // Mapping des permissions par rôle - using arrays for TypeScript compat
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
      "customer.read", "supplier.read",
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
      "inventory.read", "stock.adjust",
      "product.read", "raw_material.read",
      "report.read", "dashboard.read",
    ],
    RESPONSABLE_PRODUCTION: [
      "product.read", "raw_material.read",
      "purchase.read", "purchase.create", "purchase.validate",
      "production.read", "production.start",
      "quality.read", "quality.criterion.read",
      "report.read", "dashboard.read",
    ],
    RESPONSABLE_QUALITE: [
      "quality.read", "quality.create", "quality.update",
      "quality.block", "quality.criterion.read",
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
