# AGENT.md — Convention du Projet GestBoulan

**Version : 3.0**  
**Date : 2026-09-15**

---

## 1. Vue d'ensemble

GestBoulan est un ERP/MRP intégré pour une usine de boulangerie et agroalimentaire.

- **Backend** : Python 3.13, Flask, SQLAlchemy, PostgreSQL, JWT, RBAC
- **Frontend** : Next.js 16, TypeScript strict, Tailwind CSS 4, Zustand, RTK Query, shadcn/ui
- **Infra** : Docker Compose (PostgreSQL, Redis)

---

## 2. Structure du projet

```
GestBoulan/
├── backend/
│   ├── app/
│   │   ├── models/        # SQLAlchemy ORM
│   │   ├── routes/        # Flask Blueprints (API v1)
│   │   ├── services/      # Business logic, transactions
│   │   ├── schemas/       # Marshmallow validation
│   │   ├── permissions/   # RBAC permission definitions
│   │   ├── errors/        # Custom exceptions
│   │   ├── extensions/    # Flask extensions
│   │   ├── config/        # Configuration
│   │   └── utils/         # Utilities
│   ├── migrations/        # Alembic migrations
│   ├── tests/             # pytest tests
│   └── run.py
├── frontend/
│   ├── app/               # Next.js App Router pages
│   ├── components/        # Layout, shared, ui, providers
│   ├── lib/               # rbac.ts, auth.ts, http.ts, format.ts, utils.ts
│   ├── hooks/             # use-api-list, use-auth, use-permission, use-route-guard
│   ├── services/
│   │   ├── api/           # Module-specific API clients
│   │   ├── crud/          # CrudApi generator + configs per module
│   │   │   ├── configs/   # 10 CRUD configs (purchasing, sales, stock, etc.)
│   │   │   └── crudApi.ts # RTK Query endpoint generator
│   │   └── store.ts       # RTK Query apiSlice configuration
│   ├── middleware.ts      # Edge route protection
│   └── tests/             # Vitest tests
├── docs/                  # Documentation projet
└── docker-compose.yml
```

---

## 3. Rôles et Permissions

### 3.1 Rôles officiels (8)

| Rôle | Code | Description |
|------|------|-------------|
| Administrateur | `ADMINISTRATEUR` | Sécurité, utilisateurs, rôles, permissions, audit technique |
| Directeur | `DIRECTEUR` | Pilotage, validations, supervision, KPI |
| Responsable Production | `RESPONSABLE_PRODUCTION` | Recettes, planification, OF, suivi |
| Magasinier | `MAGASINIER` | Approvisionnements, réceptions, stock, lots, inventaires, livraisons |
| Responsable Qualité | `RESPONSABLE_QUALITE` | Contrôles, quarantaine, blocage/libération |
| Commercial | `COMMERCIAL` | Clients, commandes, ventes, livraisons |
| Comptable | `COMPTABLE` | Facturation, paiements, comptabilité, clôture |
| Opérateur | `OPERATEUR` | Exécution des OF, déclaration des résultats |

### 3.2 Ségrégation des pouvoirs

- **ADMINISTRATEUR** ne peut PAS : `accounting.create`, `accounting.validate`, `accounting.close_period`, `production.*`, `purchase.validate`, `sales.validate`, `invoice.issue`, `quality.block`
- **DIRECTEUR** ne peut PAS : `accounting.validate`, `accounting.close_period`
- **COMPTABLE** peut : `accounting.create`, `accounting.validate`, `accounting.close_period`

### 3.3 Permissions

Toutes les permissions sont définies dans :
- **Backend** : `backend/app/permissions/permissions.py` — `PERMISSION_DEFINITIONS`, `ADMINISTRATEUR_PERMISSIONS`, `ROLE_DEFAULT_PERMISSIONS`
- **Frontend** : `frontend/lib/rbac.ts` — `Permission` union type, `hasPermission()` function

**Règle :** Le backend `permissions.py` est la SOURCE DE VÉRITÉ. Le frontend `rbac.ts` DOIT TOUJOURS être synchronisé avec le backend.

### 3.4 Permissions livraison (livraisons)

| Permission | Description | Rôles autorisés |
|------------|-------------|-----------------|
| `delivery.read` | Voir les livraisons | MAGASINIER, COMMERCIAL, DIRECTEUR, ADMINISTRATEUR |
| `delivery.create` | Créer une livraison | MAGASINIER, COMMERCIAL |
| `delivery.update` | Modifier une livraison | MAGASINIER, COMMERCIAL |
| `delivery.prepare` | Préparer une livraison | MAGASINIER, COMMERCIAL |
| `delivery.ship` | Expédier une livraison | MAGASINIER, COMMERCIAL |
| `delivery.cancel` | Annuler une livraison | MAGASINIER, COMMERCIAL |

### 3.5 Permissions réception

| Permission | Description | Rôles autorisés |
|------------|-------------|-----------------|
| `receipt.read` | Voir les réceptions | MAGASINIER, COMMERCIAL, RESPONSABLE_PRODUCTION, RESPONSABLE_QUALITE, DIRECTEUR, ADMINISTRATEUR |
| `receipt.create` | Enregistrer une réception | MAGASINIER |
| `receipt.update` | Modifier une réception | MAGASINIER, COMMERCIAL, DIRECTEUR, ADMINISTRATEUR, RESPONSABLE_PRODUCTION |
| `receipt.cancel` | Annuler une réception | MAGASINIER, COMMERCIAL, DIRECTEUR, ADMINISTRATEUR, RESPONSABLE_PRODUCTION |

### 3.6 Permissions recette et utilisateur

| Permission | Description | Rôles autorisés |
|------------|-------------|-----------------|
| `recipe.publish` | Publier une recette | RESPONSABLE_PRODUCTION, DIRECTEUR, ADMINISTRATEUR |
| `user.activate` | Activer/réactiver un utilisateur | ADMINISTRATEUR, OPERATEUR |

### 3.7 Permissions settings.theme

| Permission | Description | Rôles autorisés |
|------------|-------------|-----------------|
| `settings.theme` | Gérer le thème | ADMINISTRATEUR |

---

## 4. Conventions de développement

### 4.1 Backend (Flask)

- **Routes** : Utiliser `@require_permission` decorator sur chaque endpoint
- **Services** : Toutes les opérations métier dans `services/` avec transactions SQL
- **Modèles** : Suppression logique (`is_active`, `deactivated_at`) + audit
- **Workflows** : Machine d'états avec `_require_status` guards (409 si transition illégale)
- **Tests** : `pytest` avec `test_rbac_segregation.py`, `test_*_blocking.py`, etc.

### 4.2 Frontend (Next.js)

- **Pages** : `"use client"` au début des fichiers page, `useRouteGuard` pour la protection
- **Permissions** : `usePermissions()` pour le masquage conditionnel, `useRouteGuard()` pour la redirection
- **CRUD** : Tout passage par `ResourceCrudPage` avec `configs/` (pas de code inline)
- **API** : `services/api/` pour les endpoints spécifiques, `services/crud/` pour les CRUD génériques
- **Types** : TypeScript strict — pas de `any`, interfaces exhaustives

### 4.3 Configuration CRUD

Chaque module CRUD a un fichier dans `frontend/services/crud/configs/` :
- `purchasing.tsx`, `sales.tsx`, `stock.tsx`, `production.tsx`, `quality.tsx`, etc.
- Chaque config exporte un objet `CrudResourceConfig<T>` avec : `resource`, `columns`, `schema`, `workflowActions`, `perms`, `archiveable`, `editable`
- **`archiveable: false`** par défaut pour les entités workflow (OF, livraisons, contrôles qualité)
- **`workflowActions`** doivent avoir des prédicats `visible` basés sur `row.status`

### 4.4 Workflow Actions

```typescript
workflowActions: [
  { action: "validate", label: "Valider", kind: "default", perm: "sales.validate",
    visible: (row) => row.status === "draft", confirm: { ... } },
  { action: "ship", label: "Expédier", kind: "default", perm: "sales.ship",
    visible: (row) => row.status === "ready", confirm: { ... } },
  { action: "update", label: "Modifier", kind: "default", perm: "delivery.update",
    visible: (row) => row.status === "scheduled", confirm: { ... } },
  { action: "prepare", label: "Préparer", kind: "default", perm: "delivery.prepare",
    visible: (row) => row.status === "in_progress", confirm: { ... } },
  { action: "cancel", label: "Annuler", kind: "default", perm: "delivery.cancel",
    visible: (row) => row.status === "scheduled", confirm: { ... } },
  { action: "update", label: "Modifier", kind: "default", perm: "receipt.update",
    visible: (row) => row.status === "draft", confirm: { ... } },
  { action: "cancel", label: "Annuler", kind: "default", perm: "receipt.cancel",
    visible: (row) => row.status === "draft", confirm: { ... } },
  { action: "publish", label: "Publier", kind: "default", perm: "recipe.publish",
    visible: (row) => row.status === "draft", confirm: { ... } },
  { action: "activate", label: "Activer", kind: "default", perm: "user.activate",
    visible: (row) => row.is_active === false, confirm: { ... } },
],
```

---

## 5. Architecture Backend

### 5.1 Couches

```
routes/ (Blueprints) → services/ (Business Logic, Transactions) → models/ (SQLAlchemy ORM)
```

### 5.2 Routes API

Toutes les routes sont sous `/api/v1/` via le Blueprint `api_v1`.

| Module | Blueprint | Préfixe |
|--------|-----------|---------|
| Auth | `auth` | `/api/v1/auth` |
| Users | `users` | `/api/v1/users` |
| Roles | `roles` | `/api/v1/roles` |
| Suppliers | `suppliers` | `/api/v1/suppliers` |
| Purchase Orders | `purchase-orders` | `/api/v1/purchase-orders` |
| Goods Receipts | `goods-receipts` | `/api/v1/goods-receipts` |
| Sales | `sales` | `/api/v1/sales` (orders, customers, deliveries) |
| Deliveries | `deliveries` | `/api/v1/deliveries` (sous `/sales`) |
| Stock | `stock` | `/api/v1/stock` |
| Production | `production` | `/api/v1/production` |
| Quality | `quality` | `/api/v1/quality` |
| Recipes | `recipes` | `/api/v1/recipes` |
| Billing | `billing` | `/api/v1/billing` |
| Accounting | `accounting` | `/api/v1/accounting` |
| Traceability | `traceability` | `/api/v1/traceability` |
| Receipts | `receipts` | `/api/v1/receipts` (sous `/purchase-orders`) |

### 5.3 Sécurité Backend

- JWT access 15min / refresh 7j
- RBAC `@require_permission` derrière `@jwt_required`
- Rate limiting (Flask-Limiter)
- Secrets via `.env` (gitignoré)
- Transactions SQL pour opérations critiques
- `SELECT ... FOR UPDATE` pour concurrence stock

---

## 6. Architecture Frontend

### 6.1 Stack

- Next.js 16 App Router
- TypeScript strict
- Tailwind CSS 4
- Zustand (état global : authStore)
- RTK Query (API avec cache et invalidation)
- shadcn/ui (composants)
- lucide-react (icônes)

### 6.2 Gestion d'état

- `store/authStore.ts` : Authentification (user, token, isAuthenticated)
- RTK Query : API data avec caching, invalidation par tags
- Pas de Redux — Zustand pour la simplicité

### 6.3 Protection des routes

- **Côté client** : `useRouteGuard()` hook → redirection si non autorisé
- **Côté serveur** : `middleware.ts` Edge → vérifie JWT cookie + permissions
- **Côté backend** : `@require_permission` → protection ultime

### 6.4 Middleware (`middleware.ts`)

- Vérifie le cookie `token`
- Si cookie absent → laisse passer au garde client
- Si cookie présent → décode JWT, vérifie expiration et permissions
- Routes protégées : `/dashboard`, `/references/*`, `/stock`, `/production`, `/sales`, `/deliveries`, `/quality`, `/accounting`, `/billing`, `/settings`

---

## 7. Conventions de nommage

### 7.1 Fichiers
- Pages : `page.tsx` (Next.js App Router)
- Composants : `PascalCase.tsx`
- Services/API : `camelCaseApi.ts` (ex: `salesApi.ts`)
- Configs CRUD : `camelCase.tsx` (ex: `production.tsx`)
- Hooks : `use-camelCase.ts`
- Lib : `camelCase.ts`

### 7.2 Permissions
- Format : `module.action` (ex: `delivery.ship`, `production.validate`)
- Module : `sales`, `delivery`, `production`, `quality`, `accounting`, `billing`, `stock`, `purchase`, `recipe`, `traceability`, `report`, `dashboard`, `user`, `role`, `settings`, `product`, `raw_material`, `unit`, `supplier`, `customer`
- Action : `read`, `create`, `update`, `delete`, `validate`, `start`, `complete`, `cancel`, `ship`, `prepare`, `plan`, `reserve`, `ready`, `issue`, `block`, `release`, `close_period`, `reverse`

### 7.3 Routes API
- `GET /api/v1/{module}` — Liste paginée
- `POST /api/v1/{module}` — Création
- `GET /api/v1/{module}/{id}` — Détail
- `PUT /api/v1/{module}/{id}` — Mise à jour
- `POST /api/v1/{module}/{id}/{action}` — Action workflow
- `DELETE /api/v1/{module}/{id}` — Soft delete

---

## 8. Patterns métier

### 8.1 Règle fondamentale
**Un événement métier → une transaction contrôlée → des effets cohérents sur les autres modules → une trace d'audit.**

### 8.2 Stock dérivé
- Pas de table `Stock` séparée
- `StockBatch` sans quantité stockée
- Solde calculé par `SUM(quantités signées)` des `StockMovement`
- Sorties avec `SELECT ... FOR UPDATE` et `INSUFFICIENT_STOCK` (409)

### 8.3 Workflows
- OF : `BROUILLON → PLANIFIÉ → VALIDÉ → PRÉPARATION → EN_PRODUCTION → CONTRÔLE_QUALITÉ → TERMINÉ → LIBÉRÉ` (+ `ANNULÉ` avant validation)
- Ventes : `draft → validated → reserved → preparing → ready → shipped → delivered`
- Qualité : DRAFT → FINALISED, NON_CONFORME → blocage, CONFORME → libération
- Qualité PARTIELLEMENT_CONFORME → **blocage** (pas libération)

### 8.4 Transitions d'état
- Chaque `workflowActions` a un prédicat `visible: (row) => row.status === "X"`
- Uniquement les transitions autorisées sont affichées
- Le backend refuse toute transition illégale (409)

---

## 9. Commandes utiles

### Backend
```bash
cd backend
pip install -r requirements.txt
flask db upgrade
flask seed-demo
python run.py
pytest tests/ -v
pytest tests/test_rbac_segregation.py -v
```

### Frontend
```bash
cd frontend
npm install
npm run dev
npm run build
npm run lint
npm run typecheck
npm test  # Vitest
```

### Docker
```bash
docker compose up -d postgres redis
docker compose exec postgres psql -U gestboulan -c "CREATE DATABASE gestboulan_test;"
```

---

## 10. Documentation

- `docs/ARCHITECTURE.md` — Architecture technique complète
- `docs/DATABASE.md` — Modèles de données et schémas
- `docs/API.md` — Documentation API
- `docs/AUDIT_PROJET_2026-08-25.md` — Audit initial
- `docs/AUDIT_COMPLETE_2026-08-26.md` — Audit complet
- `Cahier_des_charges_ERP_usine_pain_gateaux_friandises.docx` — Cahier des charges
- `Guide_CRUD_Workflows_ERP_Boulangerie.docx` — Guide CRUD
- `ERP_Boulangerie_Conception_Complete_8_Roles.md` — Conception 8 rôles
- `docs/superpowers/specs/` — Specs de conception
- `docs/superpowers/plans/` — Plans d'implémentation

---

## 11. Notes de maintenance

### 11.1 Code mort à supprimer
- `backend/models/production.py:_ORDER_TRANSITIONS` — non utilisé
- `backend/models/base.py:SoftDeleteMixin` doublon
- `backend/models/reference.py:SoftDeleteMixin` doublon

### 11.2 Documentation à corriger
- `ARCHITECTURE.md` : Ne plus mentionner Celery comme worker séparé (présent dans requirements.txt mais non câblé comme worker — Redis utilisé uniquement pour rate limiting)
- `ARCHITECTURE.md` : Ne plus mentionner React Router DOM (c'est Next.js App Router)

### 11.3 Réseau API (stack unifiée)
- **RTK Query** (`services/crud/crudApi.ts`) : requêtes génériques pour les CRUD, avec cache et invalidation par tags
- **apiFetch** (`lib/http.ts`) : helper fetch pour les endpoints hors CRUD (actions workflow, rapports, etc.)
- **Wrapper unifié** : `api-client.ts` existe pour encapsuler les deux mécanismes

### 11.4 Limitations ExportButton
- Le composant `ExportButton` ne supporte que les exports CSV/XLSX depuis des listes CRUD gérées par `ResourceCrudPage`
- Export de la page courante uniquement (pas de cross-page)
- Export filtré optionnel selon les paramètres de la page

### 11.5 Notes livraison
- `delivery.prepare` est implémenté dans le backend (`delivery.prepare` permission) et dans le frontend (workflowActions config)

### 11.6 Tests
- Backend : `test_rbac_segregation.py`, `test_quality_blocking.py`, `test_billing_accounting_auto.py`
- Frontend : Vitest avec React Testing Library
- Coverage cible : 80% minimum

### 11.7 Plan d'audit et correctifs
- **Phase 1** : Audit initial — Ségrégation RBAC et permissions
- **Phase 2** : Audit complet — Workflows et blocages qualité
- **Phase 3** : Correctifs — Facturation, routes manquantes, synchronisation frontend/backend

---

*Ce document est la source de vérité pour tout agent travaillant sur le projet GestBoulan.*
