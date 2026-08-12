# Plan — Jalon 3 : Fournisseurs & Achats

Date : 2026-08-12
Branche : `feature/erp-mvp`

## Objectif

Implémenter le module achats : fournisseurs, commandes d'achat (bon de commande) et réceptions de marchandises, avec cycle de vie d'état, validation de quantités et RBAC.

## Tâches TDD

1. **Modèles + migration** ✅
   - `Supplier`, `SupplierContact`, `PurchaseOrder`, `PurchaseOrderItem`, `GoodsReceipt`, `GoodsReceiptItem` + enums (`PurchaseOrderStatus`, `GoodsReceiptStatus`)
   - Migration `c5a7b8e9_user_suppliers_achats` appliquée (tête Alembic)

2. **Permissions** ✅
   - `supplier.*`, `purchase.*`, `receipt.*` (déjà déclarés dans `permissions.py`)
   - RBAC : magasinier reçoit `purchase.create`, `purchase.update` (il gère commandes + réceptions) ; directeur garde `purchase.validate`

3. **Schémas** (`app/schemas/purchasing.py`) ✅
   - `SupplierCreate/UpdateSchema`, `PurchaseOrderCreate/UpdateSchema` (+ items imbriqués), `GoodsReceiptCreateSchema`

4. **Service** (`app/services/purchasing_service.py`) ✅
   - CRUD fournisseurs (unicité code 409)
   - Cycle de commande draft→sent→received / cancelled
   - Réceptions : contrôle quantités, cumul `delivered_qty`, passage auto à `received`
   - Génération de références `ACH-`/`REC-`

5. **Routes + enregistrement** (`app/routes/purchasing.py`) ✅
   - `/suppliers`, `/purchase-orders` (+ `/send`, `/cancel`), `/goods-receipts`
   - RBAC sur chaque endpoint

6. **Seed fournisseurs** ✅
   - 4 fournisseurs démo dans `seed_service.py`

7. **Tests** ✅
   - `tests/test_purchasing_api.py` (19 tests) : RBAC, CRUD, cycle de vie, contrôles 409/422

8. **Docs** ✅
   - Section « Fournisseurs & Achats » dans `docs/ARCHITECTURE.md`

## Critères de succès

- Suite complète verte : 83 tests (64 jalon 2 + 19 jalon 3)
- Cycle de vie commande fonctionnel de bout en bout via API
- RBAC appliqué (magasinier crée/réceptionne, directeur valide, resp_prod lit)
