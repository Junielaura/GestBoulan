# Plan — Jalon 07 : Traçabilité

Date : 2026-08-13
Branche : `feature/erp-mvp`
Dépend de : jalon 04 (stock/batch), jalon 06 (production/OF)

## Objectif

Mettre en place la traçabilité bidirectionnelle des lots (matière ↔ OF ↔ produit fini) dérivée des `ProductionConsumption` / `ProductionOutput` du jalon 06, sans table redondante, plus un mécanisme de blocage en cascade des lots produits suite à une non-conformité (base du jalon 08 qualité).

## Tâches TDD

1. **Modèles + migration**
   - Étendre `StockBatch` (`app/models/stock.py`) : ajout `product_id` (FK products, nullable, index), `production_order_id` (FK production_orders, nullable, index), `parent_batch_id` (FK stock_batches, nullable, index) ; propriété `is_finished`.
   - Migration Alembic `20260813_stock_batch_finished` (colonnes + index `ix_stock_batches_product`, `ix_stock_batches_production_order`, `ix_stock_batches_parent`, `ix_stock_batches_blocked`).
   - Documenter la contrainte d'interface pour le jalon 06 : `ProductionOutput` doit renseigner `product_id`/`production_order_id`/`reference` sur le lot produit généré.

2. **Permissions**
   - Déclarer `traceability.read` dans `permissions.py` ; ajouter à `RESPONSABLE_PRODUCTION`, `RESPONSABLE_QUALITE`, `ADMINISTRATEUR`, `DIRECTEUR` (READ_ALL), consultation en lecture pour `MAGASINIER`/`OPERATEUR`.
   - `block-cascade` utilise `quality.block` (déjà existant).

3. **Schémas** (`app/schemas/traceability.py`)
   - `TraceNodeSchema` (batch + composants récursifs), `TraceOrderSchema` (inputs/outputs), `BlockImpactSchema`, `BlockCascadeSchema` (corps `{reason}`), validation `max_depth` (query, défaut 50, borné).

4. **Service** (`app/services/traceability_service.py`)
   - `upstream_trace(batch_id, max_depth=50)`, `downstream_trace(batch_id, max_depth=50)`, `trace_by_order(order_id)`, `impact_of_blocked_batch(batch_id, apply=False, reason=None, user_id=None)`.
   - Erreurs `AppError` : `BATCH_NOT_FOUND`, `PRODUCTION_ORDER_NOT_FOUND`, `TRACE_DEPTH_EXCEEDED`, `INVALID_BLOCK_REASON`, `BLOCK_NOT_ALLOWED`.
   - Blocage cascade en transaction + `SELECT ... FOR UPDATE` + `audit()` par lot.

5. **Routes + enregistrement** (`app/routes/traceability.py`)
   - `GET /api/v1/traceability/batch/<id>/upstream`, `/downstream`, `/order/<id>`, `GET /batch/<id>/block-impact`, `POST /batch/<id>/block-cascade`.
   - `@jwt_required()` + `@permission_required` sur chaque route ; doc flasgger.

6. **Seed (liens de démo)**
   - Scénario « Pain classique » : réception farine/levure → OF (jalon 06) → lot produit `LOT-PAIN-...`, permettant un parcours amont/aval de bout en bout (idempotent dans `seed_service.py`).

7. **Tests** (pytest)
   - `test_traceability_service.py` : montée/descente simple + multi-niveaux (demi-produit), `trace_by_order`, cascade `apply=False`/`apply=True` + idempotence, `max_depth`, 404/422.
   - `test_traceability_api.py` : RBAC (resp_prod lit 200, operateur 403, qualité `block-cascade` 200, magasinier 403).

8. **Docs**
   - Section « Traçabilité (jalon 07) » dans `docs/ARCHITECTURE.md` (modèle étendu, service, API, RBAC, lien jalon 08).

## Critères de succès

- Suite pytest verte (service + API) : traçabilité amont/aval vérifiable de bout en bout, y compris multi-niveaux.
- `impact_of_blocked_batch` fonctionnel : un lot matière non conforme bloque en cascade tous les lots produits dérivés avec `audit()`.
- RBAC respecté (lecture responsable_production/qualité/admin ; `block-cascade` réservé à qualité/admin).
- Cohérence avec jalon 06 (sorties de production renseignent `StockBatch.production_order_id`/`product_id`) et prêt pour le blocage qualité du jalon 08.
