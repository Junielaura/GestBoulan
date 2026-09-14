# Base de données

La base de données est PostgreSQL. Les schémas sont définis avec SQLAlchemy dans `backend/app/models/`.
Les migrations sont gérées via Flask-Migrate (Alembic) : `flask db upgrade`.

## Conventions communes

- **Soft-delete** : les entités métier héritent de `SoftDeleteMixin` (`is_active` + `deactivated_at`) défini dans `models/base.py`. La suppression logique est privilégiée.
- **Horodatage** : `TimestampMixin` ajoute `created_at` / `updated_at`.
- **Argent** : les montants sont stockés en `Numeric(14, 2)`.
- **Références automatiques** : `reference_service.generate_reference(...)` génère des codes uniques (`FAC-`, `ACH-`, `OF-`, `REC-`, `LOT-`, `AVO-`, `PAI-`...) avec verrou `pg_advisory_xact_lock` pour éviter les doublons en concurrence.

## Modules et entités principales

### Sécurité (`models/security.py`)
- `User` (login, mot de passe hashé PBKDF2, rôles), `Role`, `Permission`, `user_roles`, `role_permissions`.
- `RefreshToken` (rotation JWT : `jti` + `revoked` + `expires_at`).

### Référentiel (`models/reference.py`)
- `Unit`, `ProductCategory`, `RawMaterialCategory`.
- `Product` / `RawMaterial` (produits finis vs matières premières, `is_active` pour le soft-delete).
- **Note** : `SoftDeleteMixin`, `TimestampMixin`, `VersionMixin` sont importés depuis `models/base.py` (un seul définition).

### Achats (`models/purchasing.py`)
- `Supplier`, `SupplierContact`, `PurchaseOrder` + `PurchaseOrderItem`, `GoodsReceipt` + `GoodsReceiptItem`.

### Stock (`models/stock.py`)
- `StockLocation` (emplacement), `StockBatch` (lot, FEFO, `product_id`/`material_id`, `parent_batch_id`, `expiry_date`).
- `StockMovement` (tous les mouvements ; le stock est **dérivé**, jamais stocké).
- `StockAdjustment` + `StockAdjustmentLine`, `StockInventory` + `StockInventoryLine`.

### Gammes / Production (`models/recipe.py`, `models/production.py`)
- `Recipe` + `RecipeVersion` (immutable) + `RecipeIngredient`.
- `WorkCenter`, `ProductionOrder` + `ProductionConsumption` / `ProductionOutput` / `ProductionLoss` / `ProductionSchedule`.

### Qualité (`models/quality.py`)
- `QualityCriterion`, `QualityControl` (cible `BATCH` ou `ORDER`, XOR), `QualityResult` (+ énumérations d'état).

### Notifications (`models/notification.py`)
- `Notification` (user_id, title, message, type, read, link) — notifications système par utilisateur.

### Audit (`models/audit.py`)
- `AuditLog` (user_id, action, module, entity, entity_id, result, old_values, new_values, timestamp, ip_address, user_agent) — traçabilité complète des actions.

### Ventes (`models/sales.py`)
- `Customer`, `SalesOrder` + `SalesOrderItem`, `Delivery` + `DeliveryItem`.

### Facturation (`models/billing.py`)
- `Invoice` + `InvoiceItem`, `Payment`, `PaymentMethod`, `CreditNote`.
- `get_lettrage_stats()` retourne `{total_lettrage, payed_invoices, pending_lettrage}` via `/billing/lettrage-stats`.
- **Mécanisme de lettrage** : le lettrage consiste à associer un paiement à une facture via `lettrage_reference`. Le `Payment` stocke la référence de la facture payée (`lettrage_reference = invoice.reference`). Les statistiques de lettrage permettent de suivre les paiements associés et les factures restant à lettrer.

### Comptabilité (`models/accounting.py`)
- `Account` (5 types : `ACTIF`, `DETTE`, `CAPITAL`, `REVENUS`, `DEPENSE` ; hiérarchie via `parent_id`).
- `FiscalYear`, `AccountingPeriod`, `Journal` (5 types : `GENERAL`, `ACHAT`, `VENTE`, `BANQUE`, `CAISSE`).
- `JournalEntry` + `JournalEntryLine`, `TaxRate` (TVA 0/5/10/20 %).
- `CustomerAccount`, `SupplierAccount`, `BankAccount`, `CashRegister`, `Expense`, `ExpenseCategory`, `CostCenter`.
- **Transactions** : `create_journal_entry` et `post_journal_entry` utilisent `db.session.commit()` pour des transactions contrôlées.

## Relations clés
- `StockBatch.product_id` ↔ `Product` ; `StockBatch.material_id` ↔ `RawMaterial`.
- `ProductionOutput.batch_id` ↔ `StockBatch` ; `ProductionConsumption.batch_id` ↔ `StockBatch`.
- `QualityControl.batch_id` ↔ `StockBatch` (ou `order_id` en XOR).
- `Invoice.customer_id` ↔ `Customer` ; `CustomerAccount.account_id` ↔ `Account`.
- `JournalEntry` 1-N `JournalEntryLine` (chaque ligne pointe vers un `Account`).
