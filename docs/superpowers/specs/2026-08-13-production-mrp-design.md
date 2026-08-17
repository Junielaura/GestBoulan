# Spec — Jalon 06 : Production / MRP

**Date :** 2026-08-13
**Statut :** À valider par l'utilisateur (séquence cycle métier)
**Dépend de :** jalon 04 (stock : `material_stock`, `material_available`, `batch_qty`, `create_batch`, mouvements signés), jalon 05 (recettes : `compute_requirements`, `check_availability`, `get_current_version`)
**Préparation pour :** jalon 07 (traçabilité : lien OF → lots matières/produits), jalon 08 (qualité : contrôle qualité en fin de chaîne), jalon 11 (comptabilité : valorisation des mouvements de production)

> Références : ARCHITECTURE.md, spec jalon 5 (`docs/superpowers/specs/2026-08-13-recettes-design.md`), plan jalon 3 (`docs/superpowers/plans/2026-08-11-jalon-03-achats.md`), prompt maître §17 (MODULE PRODUCTION / MRP) et §18 (PLANIFICATION DE PRODUCTION).

## 1. Objectif

Fournir le **moteur de production** de l'usine : créer, planifier et exécuter des **ordres de fabrication (OF)** à partir des recettes validées, en consommant les matières premières du stock (sorties FEFO) et en produisant des lots de produits finis (entrées), le tout de façon transactionnelle et tracée. Le système calcule automatiquement le **rendement**, les **pertes** et les **écarts de temps**, et expose une **planification** avec alertes (manque de matière, conflit de capacité, retard, urgence).

## 2. Portée

### 2.1 Inclus
- Modèles `WorkCenter` (atelier/ligne), `ProductionOrder` (OF), `ProductionOrderItem` (lignes multi-produits, optionnel), `ProductionConsumption` (consommation matières), `ProductionOutput` (production produit fini), `ProductionLoss` (pertes), `ProductionSchedule` (planification).
- Cycle de vie de l'OF : `BROUILLON → PLANIFIÉ → VALIDÉ → PRÉPARATION → EN_PRODUCTION → CONTRÔLE_QUALITÉ → TERMINÉ → LIBÉRÉ` (+ annulation).
- Création d'OF depuis une `RecipeVersion` (`compute_requirements`) ; figeage de la recette au moment de l'OF.
- Consommation des matières (StockMovement OUT via `stock_service`), production du fini (StockMovement IN via `stock_service`), avec gardes anti-stock-négatif et respect de la disponibilité.
- Calcul rendement / pertes / écarts temps.
- Planification (vues Aujourd'hui / Demain / Semaine / Mois) + alertes.
- API `/api/v1/production/*`, RBAC, tests, seed d'OF démo, docs.

### 2.2 Exclu (jalons ultérieurs)
- **Coûts de revient / valorisation** des mouvements de production → jalon 11 (comptabilité) / jalon 12 (analytique). Les mouvements de production porteront un `cost` historique (champ prévu dans `StockMovement`), mais sa valorisation comptable n'est pas traitée ici (dette reportée, cf. §5).
- **Traçabilité descendante/remontante** lot produit → lots matières consommés → jalon 07. Le modèle stocke déjà les liens (`consumption.batch_id`, `output.batch_id`) ; les vues de traçabilité sont hors périmètre.
- **Contrôle qualité** proprement dit (critères aspect/couleur/odeur…) → jalon 08. Le statut `CONTRÔLE_QUALITÉ` existe ; les fiches QC ne sont pas créées ici (point d'ancrage prévu, cf. §5).
- **Ordonnancement fin / capacité par poste** (Gantt, temps de setup) → optimisation ultérieure ; on se limite à la capacité globale du `WorkCenter` (heures disponibles vs heures prévues).
- **Conversion d'unités** entre matières et produit (comme jalon 5) : on suppose compatibilité d'unités.

## 3. Modèle de données (`app/models/production.py`)

Tous les modèles héritent de `Base` (id, `created_at`, `updated_at`), utilisent la **suppression logique** (`is_active`, `deactivated_at`) et sont audités (`audit()` sur création/transition/suppression). Les clés étrangères utilisent `ondelete="RESTRICT"` par défaut (sauf où précisé) pour préserver l'historique.

### 3.1 Enums (`app/models/production.py` ou `enums.py`)

```python
class ProductionOrderStatus(PyEnum):
    BROUILLON = "brouillon"
    PLANIFIE = "planifie"
    VALIDE = "valide"
    PREPARATION = "preparation"
    EN_PRODUCTION = "en_production"
    CONTROLE_QUALITE = "controle_qualite"
    TERMINE = "termine"
    LIBERE = "libere"
    ANNULE = "annule"          # état transversal (hors workflow principal)

class WorkCenterStatus(PyEnum):
    ACTIF = "actif"
    INACTIF = "inactif"
    MAINTENANCE = "maintenance"

class ProductionScheduleStatus(PyEnum):
    PLANIFIE = "planifie"
    EN_COURS = "en_cours"
    TERMINEE = "terminee"
    REPORTEE = "reportee"
```

### 3.2 `WorkCenter` (atelier / ligne de production)
- `id`
- `code` (String unique, ex `WC-CUisson-01`) — unicité, 409 `DUPLICATE_WORKCENTER`
- `label` (String)
- `description` (Text, nullable)
- `capacity_hours_per_day` (Numeric > 0, défaut 8) — capacité disponible par jour ouvré
- `status` (enum `WorkCenterStatus`, défaut `ACTIF`)
- `is_active`, `deactivated_at` (soft-delete)
- `created_at`, `updated_at`
- Relation : `production_orders` (backref)

### 3.3 `ProductionOrder` (OF)
- `id`
- `reference` (String unique, format `OF-YYYYMMDD-XXXX` généré, ex `OF-20260813-0001`) — unicité 409 `DUPLICATE_ORDER_REF`
- `product_id` (FK `products.id`, RESTRICT) — produit fini cible
- `recipe_version_id` (FK `recipe_versions.id`, RESTRICT) — recette figée (immuable au moment de l'OF)
- `work_center_id` (FK `work_centers.id`, RESTRICT, nullable) — atelier d'exécution
- `qty_prevue` (Numeric > 0) — quantité à produire
- `qty_produite` (Numeric ≥ 0, défaut 0) — quantité finie produite (hors rejet)
- `qty_rejetee` (Numeric ≥ 0, défaut 0) — quantité finie rejetée
- `pertes_qty` (Numeric ≥ 0, défaut 0) — total des pertes (matières + produit, cf. `ProductionLoss`)
- `rendement` (Numeric, nullable) — calculé = `qty_produite / qty_prevue × 100` (CHECK `rendement > 0` quand renseigné)
- `temps_prevu_min` (Numeric ≥ 0, nullable) — temps prévu (dérivé recette `prep+cook × qty/qty_prevue`)
- `temps_reel_min` (Numeric ≥ 0, nullable) — temps réel (saisi à la complétion)
- `operateurs` (Integer ≥ 0, défaut 0) — nombre d'opérateurs
- `status` (enum `ProductionOrderStatus`, défaut `BROUILLON`)
- `priority` (Integer, défaut 5) — 1 (urgent) … 10 (faible)
- `is_urgent` (Boolean, défaut False) — production urgente (alerte §4 planification)
- `date_planifiee` (Date, nullable) — date cible de production
- `started_at`, `completed_at`, `released_at` (DateTime, nullable)
- `notes` (Text, nullable)
- `is_active`, `deactivated_at`
- `created_at`, `updated_at`
- Relations : `product`, `recipe_version`, `work_center`, `consumptions` (cascade), `outputs` (cascade), `losses` (cascade), `schedules` (cascade)
- Index : `ix_production_orders_status`, `ix_production_orders_date_planifiee`, `ix_production_orders_work_center_id`, `ix_production_orders_reference` (unique)
- Contraintes CHECK : `qty_prevue > 0`, `qty_produite >= 0`, `qty_rejetee >= 0`, `pertes_qty >= 0`, `temps_prevu_min >= 0`, `temps_reel_min >= 0`, `operateurs >= 0`, `rendement IS NULL OR rendement > 0`

### 3.4 `ProductionOrderItem` (lignes multi-produits — optionnel)
Utilisé si un OF produit plusieurs produits finis (ex. plateau mixte). Pour le jalon 6, un OF produit typiquement un produit ; ce modèle reste présent pour l'évolution.
- `id`, `production_order_id` (FK, CASCADE), `product_id` (FK products), `qty_prevue` (Numeric > 0), `qty_produite` (Numeric ≥ 0), `qty_rejetee` (Numeric ≥ 0)
- `is_active`, `deactivated_at`, `created_at`, `updated_at`

### 3.5 `ProductionConsumption` (consommation de matières)
- `id`, `production_order_id` (FK, CASCADE)
- `raw_material_id` (FK `raw_materials.id`, RESTRICT)
- `batch_id` (FK `stock_batches.id`, RESTRICT, nullable) — lot source consommé (FEFO)
- `qty` (Numeric > 0) — quantité consommée (inclut pertes théoriques de la recette)
- `pertes_qty` (Numeric ≥ 0, défaut 0) — pertes matière déclarées
- `is_active`, `deactivated_at`, `created_at`, `updated_at`
- Index : `ix_production_consumption_order_id`
- CHECK : `qty > 0`, `pertes_qty >= 0`

### 3.6 `ProductionOutput` (production produit fini)
- `id`, `production_order_id` (FK, CASCADE)
- `product_id` (FK `products.id`, RESTRICT)
- `batch_id` (FK `stock_batches.id`, RESTRICT, nullable) — lot produit créé
- `qty` (Numeric > 0) — quantité produite (hors rejet)
- `qty_rejetee` (Numeric ≥ 0, défaut 0)
- `is_active`, `deactivated_at`, `created_at`, `updated_at`
- CHECK : `qty > 0`, `qty_rejetee >= 0`

### 3.7 `ProductionLoss` (pertes)
- `id`, `production_order_id` (FK, CASCADE)
- `raw_material_id` (FK, nullable) OU `product_id` (FK, nullable) — l'un des deux renseigné
- `type_perte` (String, ex `matiere`, `produit`, `cuisson`, `manipulation`, `autre`)
- `qty` (Numeric > 0)
- `motif` (Text, nullable)
- `is_active`, `deactivated_at`, `created_at`, `updated_at`
- CHECK : `qty > 0`

### 3.8 `ProductionSchedule` (planification)
- `id`, `production_order_id` (FK, CASCADE)
- `work_center_id` (FK `work_centers.id`, RESTRICT)
- `date_planifiee` (Date, non null)
- `priority` (Integer, défaut 5)
- `status` (enum `ProductionScheduleStatus`, défaut `PLANIFIE`)
- `duree_prevue_min` (Numeric ≥ 0, nullable) — capacité consommée ce jour
- `is_active`, `deactivated_at`, `created_at`, `updated_at`
- Index : `ix_production_schedule_date`, `ix_production_schedule_work_center_id`

## 4. Couche service (`app/services/production_service.py`)

Fonctions transactionnelles (`db.session` + `commit` unique par opération critique), erreurs `AppError` (message + `code` + `status_code`), `audit()` sur création, transitions, consommation, production, annulation.

### 4.1 Génération de référence
`_next_order_reference()` → `OF-` + `date.today().strftime("%Y%m%d")` + `-` + séquence 4 chiffres (comptée sur les OF du jour, `SELECT COUNT ... FOR UPDATE` pour éviter les doublons concurrents).

### 4.2 Création d'OF depuis recette
`create_production_order(data)` :
- Validation : `product_id` existe et `is_finished` ; `recipe_version_id` existe, est `current` (sinon 422 `RECIPE_VERSION_NOT_CURRENT`) ; `qty_prevue > 0` ; `work_center_id` existe et `ACTIF` (sinon 422 `WORKCENTER_INACTIVE`) ; `priority` ∈ [1,10].
- Récupère `recipe_service.get_current_version(recipe_id)` et fige `recipe_version_id`.
- Calcule `temps_prevu_min` = `(prep_minutes + cook_minutes) × (qty_prevue / yield_qty)`.
- Génère `reference`, crée l'OF (`BROUILLON`), `audit("create","production","production_order",id)`, → 201.

### 4.3 Cycle de vie d'état (transitions + gardes)
`transition(order, cible)` centralise les gardes (sinon 409 `ORDER_INVALID_TRANSITION`) :
- `BROUILLON → PLANIFIE` (`plan`, permission `production.update`) : exige `date_planifiee` et `work_center_id` (sinon 422 `ORDER_MISSING_PLANNING`) ; crée/maj un `ProductionSchedule`.
- `PLANIFIE → VALIDE` (`validate`, permission `production.validate`) : exige disponibilité matières via `recipe_service.check_availability` (sinon 409 `INSUFFICIENT_STOCK` avec `details.shortfall`).
- `VALIDE → PREPARATION` (`prepare`, permission `production.start`) : réserve/désigne les lots FEFO via `stock_service.fefo_lots`.
- `PREPARATION → EN_PRODUCTION` (`start`, permission `production.start`) : pose `started_at` ; statut `EN_PRODUCTION`.
- `EN_PRODUCTION → CONTROLE_QUALITE` (`to_quality`, permission `production.complete`) : exige au moins un `ProductionOutput` (sinon 409 `ORDER_NO_OUTPUT`).
- `CONTROLE_QUALITE → TERMINE` (`complete`, permission `production.complete`) : pose `completed_at`, calcule rendement/pertes ; `audit`.
- `TERMINE → LIBERE` (`release`, permission `production.validate`) : libère le stock produit (déjà entré à la production ; statut `LIBERE` le rend disponible à la vente — ancrage jalon 07/08).
- `ANNULE` (`cancel`, permission `production.cancel`) depuis `BROUILLON/PLANIFIE/VALIDE` uniquement (sinon 409 `ORDER_NOT_CANCELLABLE`) : soft-delete + `audit`. Pas d'annulation après `PREPARATION` (consommations engagées).

### 4.4 Consommation des matières
`consume(order_id, items)` (en `EN_PRODUCTION`, sinon 409 `ORDER_NOT_IN_PRODUCTION`) :
- Pour chaque item `{raw_material_id, qty, batch_id?}` : appelle `stock_service` pour une **sortie signée** (`_apply_out_guarded` du jalon 4, `FOR UPDATE`) avec `direction=out`, `type="production"`, `reference=order.reference`. Respecte `material_stock`/`material_available` ; toute sortie > solde lève 409 `INSUFFICIENT_STOCK` (anti-stock-négatif, concurrence incluse).
- Si `batch_id` non fourni, sélection FEFO automatique via `stock_service.fefo_lots` et création de `ProductionConsumption.batch_id`.
- Crée `ProductionConsumption` + le `StockMovement` dans la **même transaction**.
- Recalcule `pertes_qty` (somme des `ProductionConsumption.pertes_qty`).

### 4.5 Production du fini
`produce(order_id, items)` (en `EN_PRODUCTION`/`CONTROLE_QUALITE`) :
- Pour chaque item `{product_id, qty, batch_id?, qty_rejetee}` : crée (ou réutilise) un `StockBatch` produit via `stock_service.create_batch` (réf `LOT-...`), puis **entrée signée** (`direction=in`, `type="production"`, `reference=order.reference`).
- Crée `ProductionOutput` + `StockMovement` IN dans la même transaction.
- Met à jour `qty_produite`/`qty_rejetee` de l'OF.

### 4.6 Calcul rendement / pertes / écarts
`_recompute(order)` :
- `qty_produite` = Σ `outputs.qty` ; `qty_rejetee` = Σ `outputs.qty_rejetee` + total rejeté.
- `pertes_qty` = Σ `consumptions.pertes_qty` + Σ `losses.qty`.
- `rendement` = `qty_produite / qty_prevue × 100` (CHECK `> 0`), `NULL` si `qty_produite == 0`.
- `ecart_temps_min` = `temps_reel_min - temps_prevu_min` (saisi à la complétion).

### 4.7 Planification & alertes
`planning(window="today"|"tomorrow"|"week"|"month", work_center_id=None)` → liste d'OF dans la fenêtre (via `date_planifiee`), triée par `priority` puis `date`.
`alerts(window=...)` → pour chaque OF planifié/validé/en_production :
- **manque matière** : `recipe_service.check_availability` → `insufficient` → alerte `ALERT_MISSING_MATERIAL` (liste des `shortfall`).
- **conflit capacité** : Σ `duree_prevue_min` des OF du même `work_center`/même jour > `capacity_hours_per_day×60` → `ALERT_CAPACITY_CONFLICT`.
- **retard** : `date_planifiee` < aujourd'hui et statut ∈ (PLANIFIE, VALIDE, PREPARATION, EN_PRODUCTION) → `ALERT_LATE`.
- **urgent** : `is_urgent` ou `priority <= 2` → `ALERT_URGENT`.

### 4.8 Codes erreur `AppError` (français)
`ORDER_NOT_FOUND` (404), `ORDER_NOT_PLANNED` (409, garde plan→valide), `ORDER_NOT_IN_PRODUCTION` (409), `ORDER_NOT_CANCELLABLE` (409), `ORDER_INVALID_TRANSITION` (409), `ORDER_NO_OUTPUT` (409), `ORDER_MISSING_PLANNING` (422), `DUPLICATE_ORDER_REF` (409), `DUPLICATE_WORKCENTER` (409), `RECIPE_VERSION_NOT_CURRENT` (422), `WORKCENTER_INACTIVE` (422), `WORKCENTER_NOT_FOUND` (404), `INSUFFICIENT_STOCK` (409, `details.shortfall`), `INVALID_ORDER_QUANTITY` (422), `INVALID_PRODUCTION_TIME` (422).

## 5. Intégration & préparation jalons ultérieurs

- **stock_service** : consommation/production = mouvements signés via `_apply_out_guarded` (anti-négatif) et `create_batch`/`batch_qty`. Principe « stock = Σ mouvements signés » respecté (jalon 4). Les `StockMovement.type` gagnent `"production"` (entrée fini / sortie matière). Les mouvements de production portent `cost` (historique achats) pour jalon 11.
- **recipe_service** : `compute_requirements(version, target_qty)` pour générer les lignes de consommation par défaut ; `check_availability` pour les gardes de validation et alertes ; `get_current_version` pour figer la recette (immutabilité — jalon 5).
- **Qualité (jalon 08)** : statut `CONTRÔLE_QUALITÉ` est le point d'ancrage ; les fiches `QualityControl` seront liées à `ProductionOrder` (et optionnellement au `ProductionOutput.batch_id`). Aucune création QC ici.
- **Traçabilité (jalon 07)** : `ProductionConsumption.batch_id` (matières) et `ProductionOutput.batch_id` (produit) préparent la remontée/descente de lots. Les vues de traçabilité sont hors périmètre.
- **Comptabilité (jalon 11)** : mouvements de production valorisés (`cost`) ; aucune écriture comptable générée ici.

## 6. API (`/api/v1/production`) & RBAC

Permissions déjà déclarées (`app/permissions/permissions.py`) : `production.read`, `production.create`, `production.update`, `production.start`, `production.complete`, `production.cancel`. À ajouter : `production.validate`, `production.plan` (cf. plan §2).

| Méthode & chemin | Action | Permission |
|---|---|---|
| GET `/production/orders?status=&work_center_id=&date_from=&date_to=&search=` | liste OF (pagination, filtres) | `production.read` |
| POST `/production/orders` | créer OF depuis recette | `production.create` |
| GET `/production/orders/<id>` | détail + consommations/outputs/losses | `production.read` |
| PUT `/production/orders/<id>` | éditer (uniquement `BROUILLON`) | `production.update` |
| POST `/production/orders/<id>/plan` | `BROUILLON→PLANIFIE` + schedule | `production.plan` |
| POST `/production/orders/<id>/validate` | `PLANIFIE→VALIDE` | `production.validate` |
| POST `/production/orders/<id>/prepare` | `VALIDE→PREPARATION` | `production.start` |
| POST `/production/orders/<id>/start` | `PREPARATION→EN_PRODUCTION` | `production.start` |
| POST `/production/orders/<id>/consume` | consommer matières (`items[]`) | `production.start` |
| POST `/production/orders/<id>/produce` | produire fini (`items[]`) | `production.complete` |
| POST `/production/orders/<id>/to-quality` | `EN_PRODUCTION→CONTROLE_QUALITE` | `production.complete` |
| POST `/production/orders/<id>/complete` | `CONTROLE_QUALITE→TERMINE` | `production.complete` |
| POST `/production/orders/<id>/release` | `TERMINE→LIBERE` | `production.validate` |
| POST `/production/orders/<id>/cancel` | annuler | `production.cancel` |
| GET `/production/planning?window=today` | vue planification | `production.read` |
| GET `/production/alerts?window=today` | alertes | `production.read` |
| GET `/production/work-centers` ; POST/GET/PUT | gestion ateliers | `production.read` / `production.create` |

RBAC (à confirmer dans `ROLE_DEFAULT_PERMISSIONS`) :
- `RESPONSABLE_PRODUCTION` : `production.*` (crée, planifie, valide, release) — déjà `create/update/start/complete/cancel`, ajouter `plan`/`validate`.
- `OPERATEUR` : `production.read` + `production.start` + `production.complete` (exécute : consomme/produit/complete, mais ne planifie ni ne valide).
- `MAGASINIER` : `production.read` (suit le stock impacté).
- `ADMIN` / `DIRECTEUR` : tout (`production.*`).

Conventions d'erreurs : JSON `{success, error:{code, message, details}}`. Codes §4.8. Statuts : 201 création, 200 actions/lecture, 404/409/422 erreurs métier.

## 7. Tests

- `tests/test_production_models.py` :
  - Contraintes CHECK (`qty_prevue>0`, `rendement>0`, pertes ≥ 0, temps ≥ 0, opérateurs ≥ 0).
  - Format référence `OF-YYYYMMDD-XXXX` et unicité.
  - Soft-delete + audit présents.
  - Unicité/RESTRICT des FK (suppression recette `current` interdite tant qu'un OF y réfère).
- `tests/test_production_service.py` :
  - `create_production_order` depuis recette → fige la version `current` ; `temps_prevu_min` proportionnel.
  - Cycle de vie complet `BROUILLON→…→LIBERE` ; gardes 409 (`ORDER_NOT_IN_PRODUCTION` pour consommer hors production, `ORDER_INVALID_TRANSITION` pour saut d'étape).
  - `validate` refuse si `check_availability` insuffisant (409 `INSUFFICIENT_STOCK` + `shortfall`).
  - `consume` crée mouvement OUT et `produce` crée lot produit + mouvement IN ; calcul `rendement`/`pertes_qty`.
  - Concurrence : 2 OF consomment simultanément la même matière → un seul OK (`FOR UPDATE`, anti-négatif).
- `tests/test_production_api.py` :
  - CRUD OF, chaque transition via son endpoint, codes 409/422.
  - `/consume` et `/produce` impactent le stock réel (`material_stock` baisse, `batch_qty` produit augmente).
  - `/planning` (windows) et `/alerts` (manque matière / capacité / retard / urgent).
  - RBAC : resp_prod planifie+valide, opérateur consomme+produit+complete (403 sur validate), magasinier lecture seule (403 sur écriture).
- `tests/test_seed.py` : OF démo créé (ex. « Pain classique × 200 » depuis `R-PAIN-001`, `WC-Cuisson-01`).

## 8. Sécurité & conformité

- **RBAC backend** : jamais de garde côté frontend seul ; chaque endpoint vérifie la permission via `@jwt_required()` + `require_permission(...)`.
- **Transactions** : consommation et production dans une seule transaction avec `SELECT … FOR UPDATE` sur les lots (anti-stock-négatif, jalon 4).
- **Audit** : chaque création, transition d'état, consommation, production et annulation tracée (`AuditLog`, module `production`).
- **Immutabilité recette** : l'OF fige `recipe_version_id` ; aucune dépendance à la recette « vivante ».
- **Soft-delete** : un OF annulé reste en base (`is_active=False`) pour l'historique et la traçabilité (jalon 07) ; pas de `DELETE` physique.
- **Validation entrée** : marshmallow sur tous les payloads (`items[]`, `qty>0`, `priority` ∈ [1,10], dates cohérentes).
- **Données sensibles** : aucune donnée personnelle hors opérateurs (compteur seulement) ; conformité minimale RGPD pour les logs d'audit (pas de secrets).

## 9. Documentation
- Section « Production / MRP (jalon 6) » dans `docs/ARCHITECTURE.md` (modèles, service, endpoints, RBAC).
- Plan d'implémentation jalon 6 (`docs/superpowers/plans/2026-08-13-jalon-06-production-mrp.md`).

## 10. Critères d'acceptation
- Un OF est créé depuis une recette `current` figée ; la référence `OF-YYYYMMDD-XXXX` est unique.
- Le cycle de vie complet est exécutable via API, avec gardes 409 sur transitions illégales.
- La consommation crée des sorties de stock réelles (FEFO) ; la production crée un lot produit + entrée de stock réelle.
- Le rendement et les pertes sont calculés automatiquement.
- La planification (fenêtres) et les alertes (manque matière, capacité, retard, urgent) fonctionnent.
- RBAC appliqué ; suite complète pytest verte.
