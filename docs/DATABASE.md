# Base de données

La base de données est PostgreSQL. Les schémas sont définis avec SQLAlchemy dans `backend/app/models/`.
Les migrations sont gérées via Flask-Migrate (Alembic) : `flask db upgrade`.

## Conventions communes

- **Soft-delete** : les entités métier héritent de `SoftDeleteMixin` (`is_active` + `deactivated_at`). La suppression logique est privilégiée.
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

### Ventes (`models/sales.py`)
- `Customer`, `SalesOrder` + `SalesOrderItem`, `Delivery` + `DeliveryItem`.

### Facturation (`models/billing.py`)
- `Invoice` + `InvoiceItem`, `Payment`, `PaymentMethod`, `CreditNote`.

### Comptabilité (`models/accounting.py`)
- `Account` (5 types : `ACTIF`, `DETTE`, `CAPITAL`, `REVENUS`, `DEPENSE` ; hiérarchie via `parent_id`).
- `FiscalYear`, `AccountingPeriod`, `Journal` (5 types : `GENERAL`, `ACHAT`, `VENTE`, `BANQUE`, `CAISSE`).
- `JournalEntry` + `JournalEntryLine`, `TaxRate` (TVA 0/5/10/20 %).
- `CustomerAccount`, `SupplierAccount`, `BankAccount`, `CashRegister`, `Expense`, `ExpenseCategory`, `CostCenter`.

## Relations clés
- `StockBatch.product_id` ↔ `Product` ; `StockBatch.material_id` ↔ `RawMaterial`.
- `ProductionOutput.batch_id` ↔ `StockBatch` ; `ProductionConsumption.batch_id` ↔ `StockBatch`.
- `QualityControl.batch_id` ↔ `StockBatch` (ou `order_id` en XOR).
- `Invoice.customer_id` ↔ `Customer` ; `CustomerAccount.account_id` ↔ `Account`.
- `JournalEntry` 1-N `JournalEntryLine` (chaque ligne pointe vers un `Account`).
