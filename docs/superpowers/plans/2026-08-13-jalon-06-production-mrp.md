# Plan — Jalon 06 : Production / MRP

Date : 2026-08-13
Branche : `feature/erp-mvp`

## Objectif

Implémenter le moteur de production (ordres de fabrication, ateliers, consommation/production de stock, rendement, pertes) et la planification avec alertes, en s'appuyant sur les jalons 4 (stock) et 5 (recettes). Respect des couches routes → services → models, erreurs `AppError`, soft-delete, audit et RBAC backend.

## Tâches TDD

1. **Modèles + migration** 
   - `WorkCenter`, `ProductionOrder`, `ProductionOrderItem`, `ProductionConsumption`, `ProductionOutput`, `ProductionLoss`, `ProductionSchedule` + enums (`ProductionOrderStatus`, `WorkCenterStatus`, `ProductionScheduleStatus`) dans `app/models/production.py`.
   - Contraintes CHECK (`qty_prevue>0`, `rendement>0`, pertes/temps/opérateurs ≥ 0), index, FK RESTRICT, soft-delete, audit.
   - Migration Alembic (tête) + ajout du `type="production"` sur `StockMovement`.
   - Seed : `WC-Cuisson-01`, `WC-Fourrage-01` (ateliers `ACTIF`).

2. **Permissions + RBAC** 
   - Déclarer `production.validate`, `production.plan` dans `permissions.py` (`production.read/create/update/start/complete/cancel` déjà présents).
   - `ROLE_DEFAULT_PERMISSIONS` : `RESPONSABLE_PRODUCTION` ← `production.*` (ajouter `plan`/`validate`) ; `OPERATEUR` ← `production.read/start/complete` ; `MAGASINIER` ← `production.read` ; `ADMIN`/`DIRECTEUR` ← tout.

3. **Schémas marshmallow** (`app/schemas/production.py`)
   - `ProductionOrderCreateSchema` (product_id, recipe_version_id, qty_prevue, work_center_id, priority, date_planifiee, notes), `ProductionOrderUpdateSchema` (BROUILLON only), `ConsumeSchema`/`ProduceSchema` (items imbriqués), `WorkCenterSchema`, `PlanningQuerySchema` (window).

4. **Service** (`app/services/production_service.py`)
   - `_next_order_reference`, `create_production_order` (fige version current, temps_prevu).
   - Cycle de vie : `plan`/`validate`/`prepare`/`start`/`to_quality`/`complete`/`release`/`cancel` avec gardes 409.
   - `consume` (StockMovement OUT via stock_service, FEFO, anti-négatif `FOR UPDATE`), `produce` (crée lot produit + StockMovement IN).
   - `_recompute` (rendement/pertes/écart temps), `planning`, `alerts` (manque matière, capacité, retard, urgent).

5. **Routes + enregistrement** (`app/routes/production.py`)
   - `/production/orders` (CRUD + `/plan`, `/validate`, `/prepare`, `/start`, `/consume`, `/produce`, `/to-quality`, `/complete`, `/release`, `/cancel`), `/production/planning`, `/production/alerts`, `/production/work-centers`.
   - RBAC sur chaque endpoint ; enregistrement du blueprint dans l'app.

6. **Seed (OF démo)** 
   - `_seed_production()` idempotent : OF « Pain classique × 200 » depuis `R-PAIN-001` / `WC-Cuisson-01`, statut `BROUILLON` (laisse l'exécution au test manuel).

7. **Tests pytest**
   - `test_production_models.py` : contraintes CHECK, format/unicité référence, soft-delete, FK RESTRICT.
   - `test_production_service.py` : création depuis recette, cycle de vie + gardes 409, validate refuse si stock insuffisant, consume→OUT / produce→IN + rendement, concurrence anti-négatif.
   - `test_production_api.py` : CRUD, transitions + codes 409/422, impact stock réel, planning/alerts, RBAC (resp_prod planifie/valide, opérateur exécute 403 sur validate, magasinier lecture seule).

8. **Docs** 
   - Section « Production / MRP (jalon 6) » dans `docs/ARCHITECTURE.md`.

## Critères de succès

- Suite complète pytest verte (jalons 1-5 + jalon 6).
- OF exécutable de bout en bout via API avec **impact stock réel** (entrée produit fini / sortie matières FEFO, anti-stock-négatif).
- Rendement et pertes calculés automatiquement ; planification (Aujourd'hui/Demain/Semaine/Mois) et alertes (manque matière, capacité, retard, urgent) fonctionnelles.
- RBAC appliqué : responsable_production crée/planifie/valide, opérateur exécute, magasinier lit, 403 sinon.
