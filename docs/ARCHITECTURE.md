# Architecture

## Vue d'ensemble

Monorepo `GestBoulan/` :
- `backend/` : API REST Flask (architecture en couches)
- `frontend/` : application Next.js (jalon frontend)
- `docs/` : documentation
- `docker-compose.yml` : postgres, redis (rate limiting), backend

## Couches backend

routes (blueprints) → services (règles métier, transactions) → models
Validation : marshmallow (schemas) côté entrée ; sérialisation côté sortie.
Erreurs : `AppError` centralisées → JSON homogène `{success, error:{code, message, details}}`.

## Dépendances principales (et justification)

| Dépendance | Justification |
|---|---|
| Flask 3 | Framework HTTP demandé au cahier des charges |
| Flask-SQLAlchemy 3 | ORM, intégration SQLAlchemy 2 |
| Flask-Migrate/Alembic | Migrations de schéma |
| Flask-JWT-Extended | Access/refresh tokens JWT, RBAC |
| Flask-Limiter | Rate limiting (protection brute force) |
| Flask-Cors | CORS restrictif |
| marshmallow | Validation & sérialisation |
| psycopg2-binary | Driver PostgreSQL |
| celery==5.4.0 | Installé mais non câblé comme worker (Redis utilisé pour rate limiting uniquement) |
| redis==5.0.8 | Cache + rate limiting |
| flasgger | Documentation OpenAPI/Swagger |
| pytest | Tests unitaires/intégration |

## Sécurité

- Mots de passe hashés (werkzeug, PBKDF2)
- JWT access 15 min / refresh 7 j, rotation, révocation en base
- RBAC côté backend (jamais seulement côté frontend)
- Rate limiting sur login et API
- Secrets via variables d'environnement, `.env.example` versionné
- Transactions SQL pour opérations critiques

## Référentiels (jalon 2)

### Modèles
- `Unit` (code, label) — unités de mesure (kg, L, pièce, boîte)
- `ProductCategory` / `RawMaterialCategory` (code, label, description)
- `Product` (`is_finished=True`) — produits finis (référence unique, prix de vente, stock_min/alert)
- `RawMaterial` (`is_finished=False`) — matières premières (référence unique, prix d'achat)

Tous les modèles utilisent une suppression logique (`is_active`, `deactivated_at`) et sont audités.

### Schémas (marshmallow)
Validation : longueur des champs, prix ≥ 0, codes/références uniques (409 CONFLIT).

### Service générique
`reference_service.py` : CRUD générique paramétrable par modèle, avec :
- Vérification unicité (`UNIQUE_HANDLERS`)
- Validation FK (`_validate_fks`)
- Protection catégorie en usage (`_guard_category_in_use` → 409 CATEGORY_IN_USE)
- Suppression logique via `soft_delete()` / `reactivate()`
- Audit sur chaque opération

### Permissions
- `unit.*`, `product_category.*`, `raw_material_category.*` — toutes permissions CRUD
- RBAC : admin (tout), responsable_production (produit, catégorie), magasinier (matières, unités), opérateur (lecture seule), etc.

### API
- `/api/v1/products`, `/raw-materials`, `/product-categories`, `/raw-material-categories`, `/units`
- GET (liste avec pagination, filtre `is_active`, recherche `search`)
- POST (création) → 201
- GET `/{id}` (détail)
- PUT `/{id}` (mise à jour) → 200
- DELETE `/{id}` (soft-delete) → 200
- POST `/{id}/reactivate` (réactivation) → 200

## Fournisseurs & Achats (jalon 3)

### Modèles (`models/purchasing.py`)
- `Supplier` (code unique, nom, email, téléphone, adresse, `is_active`) + `SupplierContact` (cascade)
- `PurchaseOrder` (référence unique `ACH-YYYYMMDD-XXXX`, fournisseur, statut draft/sent/received/cancelled, `delivered_qty`)
  - `PurchaseOrderItem` (matière première, quantité, prix unitaire, quantité reçue)
- `GoodsReceipt` (référence unique `REC-YYYYMMDD-XXXX`, commande liée, date de livraison)
  - `GoodsReceiptItem` (article de commande, quantité reçue, condition "ok/abimé/…")

### Logique métier (`services/purchasing_service.py`)
- Cycle de commande : **draft** → **sent** (`/send`, permission `purchase.validate`) → réceptions → **received** (auto)
  - ou **cancelled** (depuis draft/sent)
- Une commande ne peut être modifiée qu'à l'état **draft** (409 ORDER_NOT_DRAFT)
- Réception validée uniquement sur commande **sent** (409 ORDER_NOT_RECEIVABLE)
- Quantité reçue ≤ reste à recevoir (422 RECEIPT_EXCEEDS_ORDER) ; rejet si article déjà totalement reçu (409 ITEM_ALREADY_RECEIVED)
- Une ligne par matière première par commande (422 DUPLICATE_ORDER_LINE)
- `delivered_qty` cumulée ; passage à **received** lorsque toutes les lignes sont réglées
- Références générées automatiquement (`ACH-`/`REC-` + date + séquence)
- Un fournisseur désactivé ne peut être modifié que par réactivation (422 SUPPLIER_DISABLED)

### Permissions
- `supplier.*` (read/create/update), `purchase.*` (read/create/update/validate), `receipt.*` (read/create)
- RBAC : magasinier (crud fournisseurs, crud commandes, réceptions), responsable_production (lecture), directeur (validation `/send`), admin (tout)

### API (`/api/v1`)
- `/suppliers` — GET (liste paginée, `search`, `is_active`), POST, GET `/{id}`, PUT `/{id}`
- `/purchase-orders` — GET (pagination, `status`, `supplier_id`, `search`), POST, GET `/{id}` (avec `items`), PUT `/{id}`, POST `/{id}/send`, POST `/{id}/cancel`
- `/goods-receipts` — GET (pagination, `purchase_order_id`, `search`), POST, GET `/{id}` (avec `items`)
- Créations → 201 ; lecture/update/actions → 200

## Stock & Entrées (jalon 4)

### Modèles (`models/stock.py`)
- `StockLocation` (site/entrepôt/zone, un par défaut "Défaut / Usine principale" seeded)
- `StockBatch` (référence `LOT-...`, matière, emplacement, date d'expiration, fournisseur, référence externe, bloqué/qualité)
- `StockMovement` (direction in/out, type receipt/adjustment/inventory/…, quantité > 0 CHECK, coût historique, référence, user)
- `StockAdjustment` + `StockAdjustmentLine` (fiche draft→validated, lignes sans effet avant validation)
- `StockInventory` + `StockInventoryLine` (comptage book/count/variance)

### Principe : stock = mouvements
- Le solde n'est jamais stocké sur le lot ; il est calculé par `SUM` des quantités signées (`batch_qty`, `material_stock`).
- Les sorties s'exécutent dans une transaction avec `SELECT ... FOR UPDATE` sur `stock_batches` (`_apply_out_guarded`) : toute sortie > solde lève 409 `INSUFFICIENT_STOCK` (anti-stock-négatif, y compris en concurrence).

### Intégration achats
- `purchasing_service.create_goods_receipt` appelle `stock_service.receive_stock_from_receipt_at_create` dans la même transaction → une réception augmente le stock automatiquement.

### Service (`services/stock_service.py`)
- `ensure_default_location`, `batch_qty`, `material_stock`, `material_available`, `create_batch`
- `adjust_create/validate/cancel`, `inventory_create/complete/validate`, `fefo_lots` (FEFO par date d'expiration)

### API (`/api/v1/stock`)
- `/locations`, `/batches` (+ `/batches/<id>/movements`), `/materials`, `/adjustments`, `/inventories`
- RBAC : magasinier (lecture + mouvement + emplacement + ajustement + inventaire), resp_prod (lecture), admin (tout), autres lecture si permission

### Tests
- Contraintes CHECK (quantité > 0, coût >= 0), génération référence lot
- Entrée auto réception → stock, sortie > stock → 409, ajustement/inventaire → mouvements, FEFO
- Concurrence : 2 threads sortent la même quantité restante → un seul ok (`FOR UPDATE`)

## Recettes & Calcul des besoins (jalon 5)

### Modèles (`models/recipe.py`)
- `Recipe` (code unique `R-...`, produit fini cible, soft-delete) — une seule version `current` par recette
- `RecipeVersion` (version `"1.0"`, statut `draft|current|archived`, rendement, temps, température, instructions) — **immuable** une fois `current`/`archived`
- `RecipeIngredient` (matière, quantité pour le rendement, pertes théoriques `loss_pct`)

### Principe : versionnage immuable
- Toute édition passe par une nouvelle version : `draft` modifiable, publication → `current` (l'ancienne passe `archived`).
- `compute_requirements(version, target_qty)` = `target_qty / yield × quantity × (1 + loss_pct/100)`.
- `check_availability` compare les besoins à `stock_service.material_available` et signale `shortfall`.

### Service (`services/recipe_service.py`)
- `create_recipe`, `update_recipe`, `publish_recipe`, `version_recipe`, `list_recipes`, `get_recipe`
- `compute_requirements`, `check_availability`, `current_version()` (figeage recette pour production)

### API (`/api/v1/recipes`)
- CRUD + `/publish`, `/versions`, `/requirements`, `/availability` ; RBAC `recipe.read/create/update/version`
- `resp_prod` écrit/versionne, `opérateur` lecture seule, `directeur`/`admin` lecture (READ_ALL)

### Intégration production (jalon 6)
- L'OF fige `recipe_version_id` au moment de la création (immutabilité historique) ; la consommation reprend `compute_requirements`.

## Production / MRP (jalon 6)

### Modèles (`models/production.py`)
- `WorkCenter` (atelier/ligne, capacité heures/jour, statut actif/inactif/maintenance)
- `ProductionOrder` (OF : référence `OF-YYYYMMDD-XXXX`, produit fini, recette figée, quantités, rendement, temps, opérateurs, statut)
- `ProductionConsumption` (matière consommée + lot FEFO), `ProductionOutput` (lot produit créé), `ProductionLoss` (pertes), `ProductionSchedule` (planification), `ProductionOrderItem` (lignes multi-produits)

### Cycle de vie OF
`BROUILLON → PLANIFIÉ → VALIDÉ → PRÉPARATION → EN_PRODUCTION → CONTRÔLE_QUALITÉ → TERMINÉ → LIBÉRÉ` (+ `ANNULÉ` avant préparation). Gardes 409 sur transitions illégales ; la validation exige la disponibilité des matières (`check_availability`).

### Principe : impact stock réel
- `consume` → sorties `StockMovement` OUT (FEFO, anti-négatif `FOR UPDATE` via `stock_service`)
- `produce` → lot produit (`create_batch` avec `product_id`) + entrée `StockMovement` IN
- Rendement `qty_produite / qty_prevue × 100` et pertes calculés automatiquement

### Service (`services/production_service.py`)
- `create_production_order` (fige la version `current`), `plan/validate/prepare/start/to_quality/complete/release/cancel`
- `consume`, `produce`, `add_loss`, `planning(window)`, `alerts(window)` (manque matière, capacité, retard, urgent)

### API (`/api/v1/production`)
- `/orders` (CRUD + transitions), `/planning`, `/alerts`, `/work-centers`
- RBAC : `resp_prod` crée/planifie/valide/release, `opérateur` exécute (consume/produce/complete), `magasinier` lecture seule

### Préparation jalons suivants
- Statut `CONTRÔLE_QUALITÉ` → point d'ancrage qualité (jalon 8)
- Mouvements valorisés (`cost`) → comptabilité (jalon 11)
- `StockBatch.blocked` + blocage en cascade → contrôle qualité (jalon 8)

## Traçabilité (jalon 07)

### Modèle (`models/stock.py`)
- `StockBatch.product_id` (jalon 06) + `parent_batch_id` (FK `stock_batches.id`, nullable) → lien lot matière ↔ lot produit.
- `is_finished` ( produit fini) ; index `ix_stock_batches_blocked`, `ix_stock_batches_parent`, `ix_stock_batches_production_order`.

### Service (`services/traceability_service.py`)
- `upstream_trace(batch_id, max_depth)` : remonte lot produit → OF → `ProductionConsumption` → lots matières (récursif, multi-niveaux via lots finis intermédiaires).
- `downstream_trace` / `trace_by_order` : descente lot matière → OF → `ProductionOutput` → lots produits.
- `impact_of_blocked_batch(batch_id, apply, reason)` : impact en aval ; blocage en cascade (`blocked=True`) en transaction `FOR UPDATE` + `audit()`.
- Erreurs `BATCH_NOT_FOUND`, `PRODUCTION_ORDER_NOT_FOUND`, `TRACE_DEPTH_EXCEEDED`, `INVALID_BLOCK_REASON`, `BLOCK_NOT_ALLOWED`, `MAX_DEPTH_*`.

### API (`/api/v1/traceability`)
- `GET /batch/<id>/upstream`, `/downstream`, `/order/<id>`, `GET /batch/<id>/block-impact`, `POST /batch/<id>/block-cascade`.
- RBAC : `traceability.read` (resp_prod/resp_qualité/mag/OP via `quality.block` pour cascade).

### Intégration
- Les sorties de production (`produce`) renseignent `ProductionOutput.batch_id`/`product_id`/`production_order_id` (jalon 06) ; le lot produit est relié aux lots matières consommés par les `ProductionConsumption`. Un lot matière bloqué cascade sur ses lots produits dérivés.

## Contrôle Qualité (jalon 08)

### Modèles (`models/quality.py`)

#### Enums
- `QualityResultStatus` : `CONFORME`, `NON_CONFORME`, `PARTIELLEMENT_CONFORME`
- `QualityControlStatus` : `DRAFT`, `FINALISED`
- `QualityTargetType` : `BATCH`, `ORDER`
- `QualityCriterionCategory` : `APPEARANCE`, `PHYSICAL`, `COMPLIANCE`
- `QualityCriterionType` : `NUMERIC`, `CHOICE`, `BOOLEAN`

#### Tables
- `quality_criteria` : code, label, target_type, category, criterion_type, value_min/max, unit, is_active
- `quality_controls` : reference, target_type, batch_id/order_id (XOR), status, criterion_ids[], overall_status, release_reason
- `quality_results` : control_id, criterion_id, result, value, notes (UNIQUE control+ criterion)

### Schémas (`schemas/quality.py`)
- `QualityCriterionCreateSchema`, `QualityCriterionUpdateSchema`
- `QualityControlCreateSchema` (validation XOR target: batch_id OR order_id)
- `QualityResultCreateSchema`
- `QualityControlStatusUpdateSchema`

### Service (`services/quality_service.py`)
- **Critères** : `list_criteria`, `create_criterion`, `update_criterion`
- **Contrôles** : `list_controls`, `get_control`, `create_control`, `record_result`, `finalize_control`
- **Libération** : `release_batch_manual`

### Intégration stock/service
- `stock_service.block_batch(batch_id, reason, user_id)` : met `blocked=True` + audit
- `stock_service.release_batch(batch_id, reason, user_id)` : met `blocked=False`
- `_apply_out_guarded` : lève `CONFLICT 409 BATCH_BLOCKED` si lot bloqué
- `fefo_lots` : ne retourne que les lots non bloqués

### Workflow qualité
- Création d'un contrôle avec un ou plusieurs critères
- Enregistrement des résultats par critère
- Finalisation : calcul `overall_status` (NON_CONFORME > PARTIELLEMENT_CONFORME > CONFORME)
- Si NON_CONFORME → blocage lot + cascade tracabilité
- Si CONFORME/PARTIELLEMENT_CONFORME → libération lot

### API (`/api/v1/quality`)
- `/criteria` (GET, POST, PUT) — CRUD sur critères
- `/controls` (GET, POST) — liste et création
- `/controls/{id}/results` (POST) — enregistrer résultat
- `/controls/{id}/finalize` (POST) — finaliser et blocage/libération
- `/controls/{id}/status` (PUT) — changer statut
- `/batches/{id}/release` (POST) — libération manuelle

### RBAC
- `RESPONSABLE_QUALITE` : lecture/écriture complète (criterion.*, control.*, batch.release)
- `DIRECTEUR` / `ADMINISTRATEUR` : tout accès
- `RESPONSABLE_PRODUCTION` : lecture uniquement (`quality.read`)

### Seed démo
- `seed_quality_demo()` : crée 8 critères standards (aspect, couleur, odeur, texture, poids, emballage, étiquetage, conformité)
- `seed_traceability_demo()` : scénario complet OF → lots matière → lot produit fini (jalon 07)

## Frontend (jalon 12)

### Stack Technique
- **Next.js 16** avec App Router (routage basé sur les fichiers)
- **TypeScript** strict (type-checking complet)
- **Tailwind CSS 4** avec configuration custom (variables design tokens)
- **React 19** + **React DOM 19**
- **Zustand** pour la gestion d'état globale (store auth, global)
- **lucide-react** pour les icônes SVG
- **shadcn/ui** composants UI réutilisables
- **date-fns** pour les formats de date
- **RTK Query** (`services/store.ts`) pour les requêtes API avec cache et invalidation
- **crudApi.ts** (`services/crud/crudApi.ts`) : générateur d'endpoints CRUD génériques
- **apiFetch** (`lib/http.ts`) : helper fetch pour les endpoints hors CRUD

### Architecture Frontend

#### Layout
- `app/layout.tsx` : Provider global (AuthProvider, ReduxProvider), métadonnées
- `app/page.tsx` : Page d'accueil (redirection selon auth)
- `app/auth/login.page.tsx` : Page de connexion `(auth)/login`
- `middleware.ts` : Protection des routes côté Edge (JWT via cookie, permissions)
- `components/layout/` : Sidebar, Topbar, Breadcrumbs, NavItem, AppShell
- `components/shared/` : DataTable, StatusBadge, FilterBar, ConfirmDialog, KpiCard, ResourceCrudPage, Toaster
- `components/providers/` : AuthProvider, ReduxProvider
- `app/dashboard/page.tsx` : Tableau de bord principal (KPIs multi-modules)
- `app/deliveries/page.tsx` : Page des livraisons
- `app/reports/page.tsx` : Rapports & pilotage

#### Auth & Sécurité
- `store/authStore.ts` : Stockage local (login/logout/checkAuth)
- `lib/auth.ts` : Fonctions d'authentification (login, logout, isAuthenticated)
- `lib/rbac.ts` : Source de vérité des permissions (8 rôles, 90+ permissions)
- `middleware.ts` : Protection des routes côté Edge
- `services/api/` : Service API (get/post/put/remove, endpoints spécifiques par module)
- `services/crud/` : CrudApi générique + configs CRUD par module (10 configs)
- `types/auth.ts` : Types User, LoginResponse, RefreshResponse

#### Routage (App Router)
- `(auth)/login` - Page de connexion
- `/` - Redirection vers `/dashboard`
- `/dashboard` - Tableau de bord principal
- `/deliveries` - Livraisons
- `/accounting` - Module comptabilité (plan comptable, écritures, exercices)
- `/billing` - Facturation (factures, avoirs, moyens de paiement)
- `/billing/payments` - Paiements
- `/billing/supplier-invoices` - Factures fournisseur
- `/sales` - Module ventes (commandes, livraisons, clients)
- `/sales/orders` - Commandes
- `/stock` - Module stock
- `/purchases` - Module achats (commandes, réceptions)
- `/production` - Module production (OF, planning)
- `/quality` - Module qualité (contrôles, critères)
- `/recipes` - Module recettes
- `/references` - Module référentiels (produits, matières, unités, catégories)
- `/traceability` - Traçabilité des lots
- `/reports` - Rapports & pilotage
- `/settings` - Paramètres
- `/account` - Profil

#### Gestion d'état
- `store/globalState.ts` : État global (isConnected, chargerEnCours, erreur)
- `store/authStore.ts` : État d'authentification (user, token, isAuthenticated)
- Pas de Redux - Zustand choisi pour sa simplicité et compatibilité TypeScript

#### Style & Design System
- **Tokens de design** dans `globals.css` (variables --background, --foreground, etc.)
- **Composants shadcn/ui** personnalisés (Card, Table, Input, Button, etc.)
- **Responsive** : desktop-first, compatible tablette
- **Thème clair/sombre** supporté via classes `dark:` dans Tailwind

#### Tests
- **Vitest + RTL** : tests unitaires des composants (forms, DataTable, useCan, slices)
- **Playwright** : scénarios d'auth + 11 CRUD par module + vérification RBAC (403 géré)
- Coverage minimum 80%

#### API Client
- `services/api/` : Endpoints spécifiques par module (salesApi, billingApi, accountingApi, etc.)
- `services/crud/crudApi.ts` : Générateur d'endpoints RTK Query pour CRUD générique
- `lib/http.ts` : Helper fetch avec gestion des erreurs et retry 401
- `services/store.ts` : Configuration RTK Query apiSlice

#### Documentation
- `frontend/README.md` - Installation, scripts, configuration
- Section dans `docs/ARCHITECTURE.md` - Architecture globale
- Cohérence avec specs/plans jalons 1-11

#### Déploiement
- `npm run build` → production optimisée
- Variable `NEXT_PUBLIC_API_URL` pour l'URL de l'API backend
- Pas de secrets dans le code frontend
