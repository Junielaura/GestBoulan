# Plan — Jalon 09 : Ventes (Clients / Commandes / Livraison)

Date : 2026-08-13
Branche : `feature/erp-mvp`

## Objectif

Implémenter le module commercial complet de l'ERP : gestion des clients, prise de commande de vente avec cycle de vie `BROUILLON → VALIDÉE → RÉSERVÉE → EN_PRÉPARATION → PRÊTE → EXPÉDIÉE → LIVRÉE`, réservation de stock (lots FEFO non bloqués), préparation/expédition, et bons de livraison (BL) qui consomment la réservation et génèrent les sorties de stock des produits finis. Le jalon garantit la traçabilité des lots livrés, refuse l'expédition de lots bloqués par la qualité (jalon 08), et prépare la facturation (jalon 10).

## Tâches TDD

1. **Modèles + migration**
    - `Customer`, `SalesOrder`, `SalesOrderItem`, `Delivery`, `DeliveryItem` + enums (`CustomerType`, `CustomerStatus`, `SalesOrderStatus`, `DeliveryStatus`) dans `app/models/sales.py`.
    - Ajout de `StockMovementType.RESERVATION`/`RESERVATION_RELEASE` (soft : valeurs "reservation"/"reservation_release") ; pas de solde stocké (principe « stock = mouvements » du jalon 04).
    - Migration Alembic : tables + index (références `VTE-`/`BL-` uniques), FK `RESTRICT`/`CASCADE`/`SET NULL`, contraintes CHECK (`quantity > 0`, remises/taxes `>= 0`), soft-delete (`is_active`, `deactivated_at`).

2. **Permissions**
    - Déclarer `customer.read/create/update/delete`, `sales.read/create/update/validate/reserve/prepare/ship`, `delivery.read/create/prepare/ship` dans `permissions.py`.
    - RBAC : `COMMERCIAL` (crée commandes/clients + validate/reserve), `MAGASINIER` (prepare/ship + livraisons), `RESPONSABLE_PRODUCTION` (lecture), `ADMIN` (tout), `DIRECTEUR` (`READ_ALL` + validate).

3. **Schémas (marshmallow)** (`app/schemas/sales.py`)
    - `CustomerCreate/UpdateSchema`, `SalesOrderCreate/UpdateSchema` (+ items imbriqués `SalesOrderItemSchema`), `DeliveryCreateSchema` (+ `DeliveryItemSchema`), schémas de sortie. Validation : longueurs, email, montants ≥ 0, quantités > 0.

4. **Service** (`app/services/sales_service.py`)
    - CRUD clients (unicité 409, soft-delete gardé par commandes `CUSTOMER_HAS_ORDERS`).
    - Cycle de commande : `create_order` (copie prix vente, refus produit non fini, garde crédit `CREDIT_EXCEEDED`), `validate_order`, `reserve_order` (réservation FEFO via `stock_service.reserve_batch`, refus `STOCK_INSUFFICIENT`/`BATCH_BLOCKED`), `prepare_order`, `mark_ready`, `ship_order`, `cancel_order` (libère réservations).
    - Livraisons : `create_delivery` (BL partiel, garde `DELIVERY_EXCEEDS_ORDER`, lot réservé non bloqué), `ship_delivery` (sortie `StockMovement OUT` SALE + `RESERVATION_RELEASE` via `_apply_out_guarded` FOR UPDATE), reliquats (`remaining_qty`).
    - Ajustement `stock_service` : ajouter `reserved_qty(batch_id)`, `available_qty(batch_id)`, `reserve_batch(...)`, `release_reservation(...)` ; réviser `material_available` pour soustraire les réservations.

5. **Routes + enregistrement** (`app/routes/sales.py`)
    - `/customers` (+ `/<id>/reactivate`), `/orders` (+ `/validate`, `/reserve`, `/prepare`, `/ready`, `/ship`, `/cancel`, `/<id>/deliveries`), `/deliveries` (+ `/prepare`, `/ship`, `/cancel`).
    - RBAC + réponse homogène `{success, data|error}` ; Swagger (flasgger).

6. **Seed**
    - `_seed_sales()` idempotent : 4 clients démo (grossiste/hôtel/restaurant/supermarché) + 2 commandes démo (une `RÉSERVÉE` avec réservation FEFO, une `BROUILLON`).

7. **Tests**
    - `tests/test_sales_models.py`, `test_sales_service.py` (cycle, réservation, refus stock insuffisant/lot bloqué, livraison → sortie stock, reliquats, annulation libère réserv.), `test_sales_api.py` (RBAC, 409/422), `test_seed.py`.

8. **Docs**
    - Section « Ventes (Clients / Commandes / Livraison) (jalon 09) » dans `docs/ARCHITECTURE.md`.

## Critères de succès

- Suite pytest verte (s'ajoutant aux ~83 tests existants jalons 2-5).
- Cycle `commande → réservation → livraison` impacte réellement le stock : la livraison produit une vraie sortie `StockMovement OUT` (baisse `batch_qty`) et libère la réservation (`available_qty` remonte).
- Lot bloqué qualité (jalon 08) refusé à la réservation et à l'expédition (409 `BATCH_BLOCKED`).
- Commandes partielles / reliquats corrects (plusieurs BL, `remaining_qty` exact, commande `LIVREE` au dernier BL).
- RBAC appliqué (commercial crée/valide, magasinier prépare/expédie, 403 sinon) ; réponses homogènes `{success, error:{code,message,details}}`.
