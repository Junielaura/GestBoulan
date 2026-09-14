export type Permission =
  | "user.read" | "user.create" | "user.update" | "user.deactivate" | "user.activate"
  | "role.read" | "role.create" | "role.update"
  | "settings.update" | "settings.theme"
  | "product.read" | "product.create" | "product.update" | "product.delete"
  | "raw_material.read" | "raw_material.create" | "raw_material.update" | "raw_material.delete"
  | "supplier.read" | "supplier.create" | "supplier.update" | "supplier.delete"
  | "customer.read" | "customer.create" | "customer.update" | "customer.delete" | "customer.reactivate"
  | "stock.read" | "stock.adjust" | "stock.movement" | "stock.inventory" | "stock.location"
  | "recipe.read" | "recipe.create" | "recipe.update" | "recipe.version" | "recipe.publish"
  | "purchase.read" | "purchase.create" | "purchase.update" | "purchase.validate" | "purchase.send" | "purchase.cancel"
  | "receipt.read" | "receipt.create" | "receipt.update" | "receipt.cancel"
  | "production.read" | "production.create" | "production.update" | "production.plan" | "production.validate"
  | "production.start" | "production.complete" | "production.cancel" | "production.to_quality" | "production.losses" | "production.release"
  | "quality.read" | "quality.create" | "quality.update"
  | "quality.block" | "quality.criterion.read" | "quality.criterion.create" | "quality.criterion.update"
  | "quality.control.read" | "quality.control.create" | "quality.control.finalize"
  | "quality.batch.release"
  | "traceability.read"
  | "sales.read" | "sales.create" | "sales.update" | "sales.validate" | "sales.ready"
  | "sales.reserve" | "sales.prepare" | "sales.ship" | "sales.cancel"
  | "delivery.read" | "delivery.create" | "delivery.update" | "delivery.prepare" | "delivery.ship" | "delivery.cancel"
  | "invoice.read" | "invoice.create" | "invoice.update" | "invoice.issue" | "invoice.cancel"
  | "credit_note.read" | "credit_note.create" | "credit_note.update" | "credit_note.delete"
  | "payment.read" | "payment.create" | "payment.update" | "payment.delete"
  | "billing.read" | "accounting.read" | "accounting.create" | "accounting.update" | "accounting.validate" | "accounting.close_period" | "accounting.reverse"
  | "expense.read" | "expense.create"
  | "report.read" | "dashboard.read"
  | "notification.read" | "audit.read"
  | "unit.read" | "unit.create" | "unit.update" | "unit.delete"
  | "product_category.read" | "product_category.create" | "product_category.update" | "product_category.delete"
  | "raw_material_category.read" | "raw_material_category.create" | "raw_material_category.update" | "raw_material_category.delete";

export type Role =
  | "ADMINISTRATEUR"
  | "DIRECTEUR"
  | "COMPTABLE"
  | "COMMERCIAL"
  | "MAGASINIER"
  | "RESPONSABLE_PRODUCTION"
  | "RESPONSABLE_QUALITE"
  | "OPERATEUR";

export const hasPermission = (permission: Permission, role: Role): boolean => {
  const rolePermissions: Record<Role, Permission[]> = {
    ADMINISTRATEUR: [
      "user.read", "user.create", "user.update", "user.deactivate", "user.activate",
      "role.read", "role.create", "role.update",
      "settings.update", "settings.theme",
      "product.read", "product.create", "product.update", "product.delete",
      "raw_material.read", "raw_material.create", "raw_material.update", "raw_material.delete",
      "supplier.read", "supplier.create", "supplier.update", "supplier.delete",
      "customer.read", "customer.create", "customer.update", "customer.delete", "customer.reactivate",
      "stock.read", "stock.adjust", "stock.movement", "stock.inventory", "stock.location",
      "recipe.read", "recipe.create", "recipe.update", "recipe.version",
      "purchase.read", "purchase.create", "purchase.update",
      "receipt.read", "receipt.create", "receipt.update", "receipt.cancel",
      "quality.read", "quality.create", "quality.update",
      "quality.criterion.read", "quality.criterion.create", "quality.criterion.update",
      "quality.control.read",
      "traceability.read",
      "unit.read", "unit.create", "unit.update", "unit.delete",
      "product_category.read", "product_category.create", "product_category.update", "product_category.delete",
      "raw_material_category.read", "raw_material_category.create", "raw_material_category.update", "raw_material_category.delete",
      "invoice.read",
      "payment.read",
      "billing.read",
      "report.read", "dashboard.read",
      "notification.read", "audit.read",
    ],
    DIRECTEUR: [
      "product.read", "raw_material.read", "raw_material_category.read",
      "supplier.read", "customer.read",
      "stock.read", "stock.adjust", "stock.inventory", "stock.location",
      "recipe.read",
      "purchase.read", "purchase.create", "purchase.validate", "purchase.send", "purchase.cancel",
      "production.read", "production.plan", "production.validate",
      "sales.read", "sales.create", "sales.validate", "sales.ready", "sales.reserve", "sales.prepare", "sales.ship", "sales.cancel",
      "delivery.read", "delivery.create", "delivery.update",
      "quality.read", "quality.update", "quality.block", "quality.criterion.read",
      "traceability.read",
      "invoice.read", "credit_note.read",
      "payment.read", "billing.read",
      "report.read", "dashboard.read",
      "notification.read",
      "receipt.update", "receipt.cancel", "recipe.publish",
    ],
    COMPTABLE: [
      "product.read", "customer.read", "supplier.read",
      "invoice.read", "invoice.create", "invoice.update", "invoice.issue", "invoice.cancel",
      "credit_note.read", "credit_note.create", "credit_note.update", "credit_note.delete",
      "payment.read", "payment.create", "payment.update", "payment.delete",
      "billing.read",
      "expense.read", "expense.create",
      "accounting.read", "accounting.create", "accounting.update", "accounting.validate", "accounting.close_period", "accounting.reverse",
      "report.read", "dashboard.read",
      "notification.read", "settings.theme",
    ],
    COMMERCIAL: [
      "product.read", "customer.read", "customer.create", "customer.update", "customer.reactivate",
      "sales.read", "sales.create", "sales.update", "sales.validate",
      "sales.reserve", "sales.prepare", "sales.ready", "sales.ship", "sales.cancel",
      "purchase.cancel",
      "delivery.read", "delivery.create", "delivery.update", "delivery.prepare", "delivery.ship", "delivery.cancel",
      "invoice.read",
      "billing.read",
      "stock.read", "report.read", "dashboard.read",
      "notification.read",
      "receipt.read", "receipt.update", "receipt.cancel",
    ],
    MAGASINIER: [
      "product.read", "raw_material.read", "raw_material.create", "raw_material.update", "raw_material.delete",
      "raw_material_category.read", "raw_material_category.create", "raw_material_category.update", "raw_material_category.delete",
      "unit.read", "unit.create", "unit.update", "unit.delete",
      "supplier.read", "supplier.create", "supplier.update", "supplier.delete",
      "stock.read", "stock.adjust", "stock.movement", "stock.inventory", "stock.location",
      "purchase.read", "purchase.create", "purchase.update",
      "receipt.read", "receipt.create", "receipt.update", "receipt.cancel",
      "production.read", "traceability.read",
      "quality.read", "quality.criterion.read", "quality.control.read",
      "delivery.read", "delivery.create", "delivery.update", "delivery.prepare", "delivery.ship", "delivery.cancel",
      "report.read", "dashboard.read",
      "notification.read",
    ],
    RESPONSABLE_PRODUCTION: [
      "product.read", "raw_material.read",
      "product_category.read", "product_category.create", "product_category.update", "product_category.delete",
      "recipe.read", "recipe.create", "recipe.update", "recipe.version", "recipe.publish",
      "stock.read",
      "purchase.read", "purchase.create", "purchase.update", "purchase.validate", "purchase.send", "purchase.cancel",
      "receipt.read", "receipt.create", "receipt.update", "receipt.cancel",
      "production.read", "production.create", "production.update", "production.plan",
      "production.validate", "production.start", "production.complete", "production.cancel",
      "production.to_quality", "production.losses", "production.release",
      "quality.read", "quality.criterion.read", "quality.control.read",
      "traceability.read",
      "report.read", "dashboard.read",
      "notification.read",
      "sales.read",
    ],
    RESPONSABLE_QUALITE: [
      "product.read", "raw_material.read", "stock.read", "production.read",
      "quality.read", "quality.create", "quality.update",
      "quality.block", "quality.criterion.read", "quality.criterion.create", "quality.criterion.update",
      "quality.control.read", "quality.control.create", "quality.control.finalize",
      "quality.batch.release",
      "traceability.read",
      "report.read", "dashboard.read",
      "notification.read",
      "receipt.read",
    ],
    OPERATEUR: [
      "product.read", "raw_material.read", "recipe.read", "stock.read",
      "production.read", "production.start", "production.complete",
      "quality.read",
      "notification.read", "user.activate",
    ],
  };

  const permissionsList = rolePermissions[role] || [];
  return permissionsList.includes(permission);
};

export const useHasPermission = (permission: Permission) => {
  return (role: Role): boolean => hasPermission(permission, role);
};

export const hasAllPermissions = (permissions: Permission[], role: Role): boolean => {
  return permissions.every((perm) => hasPermission(perm, role));
};
