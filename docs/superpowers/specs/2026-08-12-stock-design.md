# Spec — Jalon 4 : Stock & Entrées

**Date :** 2026-08-12
**Statut :** Validé par l'utilisateur (approche A : solde calculé par `SUM` des mouvements)
**Dépend de :** jalon 3 (Fournisseurs & Achats) — intégration réception → stock

## 1. Objectif

Implementer le module stock : emplacements, lots (avec dates d'expiration et FEFO), mouvements de stock, entrées automatiques via les réceptions de marchandises (jalon 3), fiches d'ajustement et inventaires de comptage. Le solde de stock est **calculé à la volée** par la somme des mouvements — aucune colonne de quantité modifiable n'est stockée sur le lot (§4.10 de la spec ERP).

## 2. Portée

### 2.1 Inclus
- `StockLocation` (site/entrepôt/zone, un par défaut), seeded
- `StockBatch` (lots matières, dates d'expiration, fournisseur, référence externe, blocage qualité)
- `StockMovement` (entrées/sorties/ajustements/inventaires, coût historique, référence, CHECK quantité>0)
- Entrée de stock **automatique** à chaque réception de marchandises
- Solde calculé (`SUM` signé des mouvements), anti-stock-négatif via `FOR UPDATE` en transaction
- FEFO : sélection des lots par `expiry_date ASC NULLS LAST` (helpers prêts pour la Production)
- `StockAdjustment` (fiche : draft → validate → mouvements)
- `StockInventory` + `StockInventoryLine` (comptage : book/count/variance → mouvements)
- API `/api/v1/stock/*`, RBAC, tests (dont un test de concurrence), docs

### 2.2 Exclu (jalons ultérieurs)
- Réservations de vente (`stock.reservation`), consommations/sorties de production, entrées de production
- Mouvements de vente / livraison
- Blocage qualité automatique complet (champs préparés, logique dans le jalon Qualité)

## 3. Modèle de données (`app/models/stock.py`)

### 3.1 Enums
```python
class StockMovementDirection(PyEnum):
    IN = "in"
    OUT = "out"

class StockMovementType(PyEnum):
    RECEIPT = "receipt"               # entrée via réception
    ADJUSTMENT = "adjustment"         # entrée/sortie correctrice
    INVENTORY = "inventory"           # écart de comptage
    PRODUCTION_CONSUME = "production_consume"   # réservé (jalon Production)
    PRODUCTION_OUTPUT = "production_output"     # réservé (jalon Production)
    SALE = "sale"                     # réservé (jalon Ventes)
    RESERVATION = "reservation"       # réservé (jalon Ventes)

class AdjustmentStatus(PyEnum):
    DRAFT = "draft"
    VALIDATED = "validated"
    CANCELLED = "cancelled"

class InventoryStatus(PyEnum):
    DRAFT = "draft"
    COMPLETE = "complete"
    VALIDATED = "validated"
```

### 3.2 `StockLocation`
- `id`, `code` (unique), `label`, `site` (défaut "Usine principale"), `warehouse`, `zone` (nullable), `is_default`, `is_active`

### 3.3 `StockBatch`
- `id`, `reference` (`LOT-<TYPE>-<AAAAMMJJ>-<NNN>`), `material_id` (FK raw_materials, NOT NULL), `location_id` (FK stock_locations, NOT NULL)
- `received_at`, `expiry_date` (nullable), `supplier_id` (nullable, FK suppliers), `external_reference` (nullable, n° lot fournisseur), `is_active`, `blocked` (nullable boolean)
- **Pas de colonne quantité** (solde calculé)
- Unique : (`material_id`, `external_reference`) quand `external_reference` non null ; sinon référence unique

### 3.4 `StockMovement`
- `id`, `batch_id` (FK stock_batches), `direction` (IN/OUT), `movement_type` (enum)
- `quantity` (Numeric >0, CHECK), `unit_cost` (nullable, `>=0` si non null), `reference` (réf. externe : bon de réception, OF…), `created_at` (immutable), `user_id` (nullable), `notes`
- Contraintes : `CHECK (quantity > 0)`, `CHECK (unit_cost IS NULL OR unit_cost >= 0)`

### 3.5 `StockAdjustment` + `StockAdjustmentLine`
- `StockAdjustment` : `id`, `reference` (unique `ADJ-...`), `reason`, `status` (enum), `created_at`, `validated_at`, `created_by`, `validated_by`
- `StockAdjustmentLine` : `adjustment_id`, `batch_id`, `direction` (IN/OUT), `quantity` (>0), `unit_cost` (nullable)
  - La fiche DRAFT porte ses lignes sans effet stock ; les mouvements `StockMovement(type='adjustment')` ne sont créés qu'à la validation.

### 3.6 `StockInventory` + `StockInventoryLine`
- `StockInventory` : `id`, `reference` (unique `INV-...`), `location_id`, `status` (enum), `counted_at`, `created_by`, `validated_by`
- `StockInventoryLine` : `inventory_id`, `batch_id`, `book_quantity`, `counted_quantity`, `variance (= counted - book)`
- À la **validation** : pour chaque ligne d'écart ≠ 0, un `StockMovement(type='inventory')` (IN si écart>0, OUT si écart<0, avec arbitrage du solde)

## 4. Couche service (`app/services/stock_service.py`)

Fonctions transactionnelles ; les opérations de **sortie** s'exécutent dans une transaction avec `SELECT ... FOR UPDATE` sur les lignes `stock_batches` concernées.

- `ensure_default_location()` : crée idempotemment l'emplacement "Défaut / Usine principale" (appelé au seed).
- `lot_reference(prefix, date)` : génère `LOT-<TYPE>-<AAAAMMJJ>-<NNN>` (séquence journalière).
- `latest_batch_qty(batch_id)` : `SUM(quantity)` signé des mouvements du lot.
- `material_stock(material_id, location_id=None)` : solde agrégé par matière (toutes directions signées).
- `material_available(material_id)` : alias de `material_stock` excluant les lots `blocked` (pour consommation/vente).
- `create_batch(...)` : crée un lot (validation matière + emplacement + cohérence dates `expiry >= received`).
- `receive_stock_from_receipt(receipt, receipt_items)` : **entrée automatique** — pour chaque ligne, crée ou réutilise un `StockBatch` (clé `(material_id, external_reference, location_id)`) puis insère un `StockMovement(IN, type=receipt, unit_cost, reference=bon de réception)`.
- `_apply_out_guarded(batch_id, qty, type, reference, unit_cost)` : dans une transaction, `FOR UPDATE` sur le lot, calcule le solde, lève 409 `INSUFFICIENT_STOCK` si insuffisant, sinon insère la sortie.
- `adjust_create(data)` / `adjust_validate(id)` / `adjust_cancel(id)` :
  - `adjust_create` → fiche DRAFT avec `StockAdjustmentLine` (direction + quantité + lot)
  - `adjust_validate` → crée les `StockMovement(type='adjustment')` (`_apply_out_guarded` pour les OUT, entrées directes pour les IN), passe à VALIDATED
- `inventory_create(location_id)` : fiche DRAFT, calcule le `book_quantity` de chaque lot sur la location.
- `inventory_complete(id)` : l'utilisateur renseigne `counted_quantity` (statut COMPLETE).
- `inventory_validate(id)` : pour chaque écart ≠ 0, applique un mouvement `inventory` (IN direct / OUT gardé), passe à VALIDATED.
- `fefo_lots(material_id, qty)` : liste les lots par `expiry_date ASC NULLS LAST`, avec solde cumulé ; vérifie disponibilité ≥ qty (helper pour la Production).

## 5. Intégration réception → stock

`purchasing_service.create_goods_receipt` appelle `stock_service.receive_stock_from_receipt(...)` **dans la même transaction** (un seul commit). Aucun changement de contrat HTTP ; garantit le critère « Réception → stock augmenté ».

## 6. API (`/api/v1/stock`) & RBAC

Permissions (existantes dans `permissions.py`, à réutiliser/activer) :
- `stock.read`, `stock.movement`, `stock.adjust`, `stock.inventory`, `stock.location`

Routes (préfixe `/api/v1/stock`) :
| Méthode & chemin | Rôle | Permission |
|---|---|---|
| GET `/stock/materials?search=&location_id=` | solde par matière (paginé) | `stock.read` |
| GET `/stock/batches?material_id=&location_id=` | lots + solde (paginé) | `stock.read` |
| POST `/stock/batches` | création manuelle de lot | `stock.movement` |
| GET `/stock/batches/<id>/movements` | mouvements d'un lot | `stock.read` |
| GET `/stock/locations` / POST `/stock/locations` | liste / création emplacement | `stock.read` / `stock.location` |
| POST `/stock/adjustments` | créer fiche (DRAFT) | `stock.adjust` |
| POST `/stock/adjustments/<id>/validate` / `/cancel` | valider / annuler | `stock.adjust` |
| POST `/stock/inventories` | créer fiche (DRAFT) | `stock.inventory` |
| POST `/stock/inventories/<id>/complete` | renseigner comptage | `stock.inventory` |
| POST `/stock/inventories/<id>/validate` | valider (mouvements) | `stock.inventory` |

RBAC (mise à jour `ROLE_DEFAULT_PERMISSIONS`) :
- **MAGASINIER** : `stock.read, stock.movement, stock.location, stock.adjust, stock.inventory`
- **RESPONSABLE_PRODUCTION** : `stock.read`
- **ADMINISTRATEUR** : tous
- autres rôles : lecture via permissions existantes (DIRECTEUR/COMPTABLE décident de la lecture si utile)

Conventions d'erreurs : JSON `{success, error:{code, message, details}}`, codes supplémentaires :
- `INSUFFICIENT_STOCK` (409), `NOT_FOUND`/`..._NOT_FOUND`, `INVALID_QUERY_PARAM`, `CHECK_CONSTRAINT` (422 via validation service)

## 7. Tests

- `test_stock_models.py` : contraintes CHECK (quantity ≤ 0, unit_cost < 0) → 422/DBError ; génération référence lot ; clé `(material_id, external_reference)`.
- `test_stock_api.py` :
  - Entrée auto : réception → `material_stock` > 0 ; lot créé
  - Sortie > stock → 409 `INSUFFICIENT_STOCK` (non-négatif)
  - Fiche ajustement : create → validate → solde modifié
  - Inventaire : create → count → validate → écart reflété en mouvement `inventory`
  - RBAC : magasinier OK, operateur/vendeur refusé (403)
  - FEFO : ordre de consommation par date d'expiration
- `test_stock_concurrency.py` : **2 threads** tentent de sortir la dernière quantité restante d'un lot → un seul réussi (`FOR UPDATE`), l'autre reçoit `INSUFFICIENT_STOCK`. Nécessite **PostgreSQL** (base de test dédiée, cf. spec §9).

## 8. Documentation
- Section « Stock & traçabilité » dans `docs/ARCHITECTURE.md`
- Plan jalon 04

## 9. Critères d'acceptation
- Réception → stock augmenté automatiquement, transactional
- Pas de stock négatif (sorties > solde refusées)
- Inventaire et ajustement génèrent des mouvements traçables
- FEFO disponible (sélection par date d'expiration)
- RBAC respecté ; tous les nouveaux tests verts ; suite complète verte