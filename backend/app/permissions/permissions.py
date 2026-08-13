PERMISSION_DEFINITIONS = {
    # Administration
    "user.read": "Voir les utilisateurs",
    "user.create": "Créer un utilisateur",
    "user.update": "Modifier un utilisateur",
    "user.deactivate": "Activer/désactiver un utilisateur",
    "role.read": "Voir les rôles",
    "role.create": "Créer un rôle",
    "role.update": "Modifier un rôle",
    "audit.read": "Voir le journal d'audit",
    "settings.update": "Modifier les paramètres",
    # Produits
    "product.read": "Voir les produits",
    "product.create": "Créer un produit",
    "product.update": "Modifier un produit",
    "product.delete": "Archiver un produit",
    # Matières premières
    "raw_material.read": "Voir les matières premières",
    "raw_material.create": "Créer une matière première",
    "raw_material.update": "Modifier une matière première",
    "raw_material.delete": "Archiver une matière première",
    # Fournisseurs
    "supplier.read": "Voir les fournisseurs",
    "supplier.create": "Créer un fournisseur",
    "supplier.update": "Modifier un fournisseur",
    # Clients
    "customer.read": "Voir les clients",
    "customer.create": "Créer un client",
    "customer.update": "Modifier un client",
    # Stock
    "stock.read": "Voir le stock",
    "stock.adjust": "Ajuster le stock",
    "stock.movement": "Enregistrer un mouvement",
    "stock.inventory": "Réaliser un inventaire",
    "stock.location": "Gérer les emplacements de stock",
    # Recettes
    "recipe.read": "Voir les recettes",
    "recipe.create": "Créer une recette",
    "recipe.update": "Modifier une recette",
    "recipe.version": "Versionner une recette",
    # Achats
    "purchase.read": "Voir les achats",
    "purchase.create": "Créer une commande d'achat",
    "purchase.update": "Modifier une commande d'achat",
    "purchase.validate": "Valider une commande d'achat",
    "receipt.read": "Voir les réceptions",
    "receipt.create": "Enregistrer une réception",
    # Production
    "production.read": "Voir la production",
    "production.create": "Créer un ordre de fabrication",
    "production.update": "Modifier un ordre de fabrication",
    "production.start": "Démarrer une production",
    "production.complete": "Terminer une production",
    "production.cancel": "Annuler une production",
    # Qualité
    "quality.read": "Voir le contrôle qualité",
    "quality.create": "Créer un contrôle qualité",
    "quality.update": "Mettre à jour un contrôle qualité",
    "quality.block": "Bloquer/libérer un lot",
    # Ventes
    "sales.read": "Voir les commandes clients",
    "sales.create": "Créer une commande client",
    "sales.update": "Modifier une commande client",
    "sales.validate": "Valider une commande client",
    "delivery.read": "Voir les livraisons",
    "delivery.create": "Créer une livraison",
    # Unités
    "unit.read": "Voir les unités",
    "unit.create": "Créer une unité",
    "unit.update": "Modifier une unité",
    "unit.delete": "Archiver une unité",
    # Catégories de produits
    "product_category.read": "Voir les catégories de produits",
    "product_category.create": "Créer une catégorie de produits",
    "product_category.update": "Modifier une catégorie de produits",
    "product_category.delete": "Archiver une catégorie de produits",
    # Catégories de matières premières
    "raw_material_category.read": "Voir les catégories de matières premières",
    "raw_material_category.create": "Créer une catégorie de matières premières",
    "raw_material_category.update": "Modifier une catégorie de matières premières",
    "raw_material_category.delete": "Archiver une catégorie de matières premières",
    # Facturation & paiements
    "invoice.read": "Voir les factures",
    "invoice.create": "Créer une facture",
    "invoice.issue": "Émettre une facture",
    "payment.read": "Voir les paiements",
    "payment.create": "Enregistrer un paiement",
    "expense.read": "Voir les dépenses",
    "expense.create": "Enregistrer une dépense",
    # Comptabilité
    "accounting.read": "Voir la comptabilité",
    "accounting.create": "Créer une écriture comptable",
    "accounting.validate": "Valider une écriture comptable",
    "accounting.close_period": "Clôturer une période comptable",
    # Reporting
    "report.read": "Voir les rapports",
    "dashboard.read": "Voir les tableaux de bord",
    "notification.read": "Voir les notifications",
}

READ_ALL = {
    "user.read", "role.read", "product.read", "raw_material.read", "supplier.read",
    "customer.read", "stock.read", "recipe.read", "purchase.read", "receipt.read",
    "production.read", "quality.read", "sales.read", "delivery.read", "invoice.read",
    "payment.read", "expense.read", "accounting.read", "report.read", "dashboard.read",
    "notification.read", "audit.read",
    "unit.read", "unit.create", "unit.update", "unit.delete",
    "product_category.read", "product_category.create", "product_category.update", "product_category.delete",
    "raw_material_category.read", "raw_material_category.create", "raw_material_category.update", "raw_material_category.delete",
}

ROLE_DEFAULT_PERMISSIONS = {
    "ADMINISTRATEUR": set(PERMISSION_DEFINITIONS.keys()),
    "DIRECTEUR": READ_ALL | {
        "purchase.validate", "invoice.issue", "quality.block", "accounting.validate",
        "accounting.close_period",
    },
    "RESPONSABLE_PRODUCTION": {
        "product.read", "raw_material.read", "product.create", "product.update",
        "product_category.read", "product_category.create", "product_category.update",
        "product_category.delete",
        "recipe.read", "recipe.create", "recipe.update", "recipe.version",
        "stock.read", "purchase.read", "receipt.read", "production.read",
        "production.create", "production.update",
        "production.start", "production.complete", "production.cancel",
        "quality.read", "quality.create", "quality.update",
        "report.read", "dashboard.read", "notification.read",
    },
    "MAGASINIER": {
        "product.read", "raw_material.read", "raw_material.create",
        "raw_material.update", "raw_material.delete",
        "raw_material_category.read", "raw_material_category.create",
        "raw_material_category.update", "raw_material_category.delete",
        "unit.read", "unit.create", "unit.update", "unit.delete",
        "supplier.read", "supplier.create", "supplier.update",
        "stock.read", "stock.adjust", "stock.movement", "stock.inventory",
        "stock.location",
        "purchase.read", "purchase.create", "purchase.update",
        "receipt.read", "receipt.create",
        "production.read", "dashboard.read", "notification.read",
    },
    "RESPONSABLE_QUALITE": {
        "product.read", "raw_material.read", "stock.read", "production.read",
        "quality.read", "quality.create", "quality.update", "quality.block",
        "report.read", "dashboard.read", "notification.read",
    },
    "COMMERCIAL": {
        "product.read", "customer.read", "customer.create", "customer.update",
        "sales.read", "sales.create", "sales.update", "sales.validate",
        "delivery.read", "delivery.create", "invoice.read",
        "stock.read", "report.read", "dashboard.read", "notification.read",
    },
    "COMPTABLE": {
        "product.read", "customer.read", "supplier.read", "invoice.read",
        "invoice.create", "invoice.issue", "payment.read", "payment.create",
        "expense.read", "expense.create", "accounting.read", "accounting.create",
        "accounting.validate", "accounting.close_period", "report.read",
        "dashboard.read", "notification.read",
    },
    "OPERATEUR": {
        "product.read", "raw_material.read", "recipe.read", "stock.read",
        "production.read", "quality.read", "notification.read",
    },
}
