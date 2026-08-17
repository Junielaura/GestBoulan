# Spec — Jalon 12 : Frontend (Next.js)

**Date :** 2026-08-13
**Auteur :** Architecte frontend senior (GestBoulan)
**Dépend de :** jalons 1-11 (API backend REST `/api/v1/...` livrée et à venir)
**Préparation pour :** déploiement / docker (phase 9), documentation finale (phase 10)
**Statut :** Spécification frontend du MVP — à implémenter module par module (phase 5).

---

## 1. Objectif

Fournir l'application web complète du ERP GestBoulan couvrant **tous** les modules métier de l'usine de boulangerie/pâtisserie :

- **Auth & RBAC** : login JWT, rafraîchissement, profil, garde de routes, navigation conditionnelle.
- **Référentiels** : produits finis, matières premières, catégories, unités.
- **Achats** : fournisseurs, bons de commande, réceptions.
- **Stock** : emplacements, lots, mouvements, ajustements, inventaires, FEFO.
- **Recettes** : CRUD versionné + moteur de besoins + disponibilité.
- **Production** (jalon 6) : ordres de fabrication, consommation, planning.
- **Traçabilité** (jalon 7) : historique des lots, mouvements, rapports.
- **Qualité** (jalon 8) : contrôles, non-conformités, alertes.
- **Ventes** (jalon 9) : clients, devis, commandes, livraisons.
- **Facturation** (jalon 10) : factures, avoirs, paiements, échéanciers.
- **Comptabilité** (jalon 11) : plan comptable, journaux, écritures, trésorerie, bilans.

L'application doit offrir navigation RBAC, CRUD complets, tableaux paginés/filtrables, formulaires validés, modales de confirmation, notifications, badges de statut, graphiques (Recharts) et tableaux de bord (cartes KPI). L'ensemble respecte le **design system** défini (§6) et le format de réponse API homogène `{success, data|error:{code,message,details}}`.

---

## 2. Portée

### 2.1 Inclus
- SPA Next.js (App Router) + TypeScript strict.
- Couche de communication API centralisée (RTK Query) avec interception JWT + gestion d'erreurs homogène.
- État client minimal via Zustand (session/auth, préférences UI).
- UI par module : liste (tableau paginé + filtres + recherche), formulaire création/édition, écran de détail, actions d'état (publier, envoyer, annuler, valider…).
- Dashboards par module avec Recharts (KPI + graphes).
- Garde de routes côté client + menu conditionnel selon permissions (le backend reste l'autorité).
- Design system cohérent, responsive desktop/tablette.
- Tests : Vitest + React Testing Library (composants clés) + Playwright (smoke e2e auth + 1 CRUD/module).

### 2.2 Exclu (jalons ultérieurs)
- Application mobile native (l'UI reste responsive web, pas d'app iOS/Android dédiée).
- Reporting avancé / BI hors tableaux de bord de base (exports PDF/Excel à préparer mais hors périmètre MVP strict).
- Scan codes-barres/QR (architecture préparée via `reference`/`code` affichés, pas d'implémentation obligatoire).
- Implémentation backend des modules 6-11 (ceci est une spec frontend ; les API correspondantes sont consommées dès leur livraison).

---

## 3. Architecture frontend

### 3.1 Arborescence

```text
frontend/
├── app/                         # Routes App Router (présentation)
│   ├── layout.tsx              # Root : providers (QueryClient, Theme, Toaster)
│   ├── page.tsx                # Redirect → /login ou /dashboard
│   ├── (auth)/
│   │   └── login/page.tsx
│   └── (dashboard)/
│       ├── layout.tsx          # Sidebar + Topbar + Breadcrumbs + AuthGate
│       ├── dashboard/page.tsx  # Tableau de bord global (KPI)
│       ├── references/products/page.tsx
│       ├── references/raw-materials/page.tsx
│       ├── references/categories/page.tsx
│       ├── references/units/page.tsx
│       ├── purchases/suppliers/page.tsx
│       ├── purchases/purchase-orders/page.tsx
│       ├── purchases/goods-receipts/page.tsx
│       ├── stock/locations/page.tsx
│       ├── stock/batches/page.tsx
│       ├── stock/materials/page.tsx
│       ├── stock/adjustments/page.tsx
│       ├── stock/inventories/page.tsx
│       ├── recipes/page.tsx
│       ├── recipes/[id]/page.tsx
│       ├── production/orders/page.tsx
│       ├── production/schedule/page.tsx
│       ├── traceability/page.tsx
│       ├── quality/page.tsx
│       ├── sales/customers/page.tsx
│       ├── sales/orders/page.tsx
│       ├── sales/deliveries/page.tsx
│       ├── billing/invoices/page.tsx
│       ├── billing/credit-notes/page.tsx
│       ├── accounting/journal/page.tsx
│       ├── accounting/treasury/page.tsx
│       ├── accounting/reports/page.tsx
│       ├── account/page.tsx     # Profil + changement mot de passe
│       └── settings/page.tsx
│
├── features/                   # Logique par module (composants + écrans)
│   ├── auth/        (useLoginForm, AuthGuard, RoleGate)
│   ├── references/  (ProductsTable, ProductForm, ProductDetail)
│   ├── purchasing/  (SuppliersTable, PurchaseOrderForm, ReceiptForm, StatusBadge)
│   ├── stock/        (BatchesTable, FefoChart, AdjustmentForm, InventoryForm)
│   ├── recipes/      (RecipesTable, RecipeForm, VersionTimeline, RequirementsPanel)
│   ├── production/   (ProductionOrdersTable, OFCreateWizard, ScheduleGantt)
│   ├── traceability/ (LotHistory, MovementTimeline)
│   ├── quality/      (ControlsTable, NonConformanceForm)
│   ├── sales/        (CustomersTable, SalesOrderForm, DeliveryForm)
│   ├── billing/      (InvoicesTable, InvoiceForm, CreditNoteForm)
│   └── accounting/   (JournalTable, TreasuryChart, ReportsView)
│
├── services/                  # RTK Query + store
│   ├── store.ts               # configureStore (apiReducer + middleware)
│   └── api/
│       ├── baseQuery.ts       # fetch base + JWT intercept + unwrap {success,data} / throw {error}
│       ├── index.ts           # createApi (reducerPath "erpApi", tagTypes)
│       ├── authApi.ts
│       ├── referencesApi.ts
│       ├── purchasingApi.ts
│       ├── stockApi.ts
│       ├── recipesApi.ts
│       ├── productionApi.ts
│       ├── traceabilityApi.ts
│       ├── qualityApi.ts
│       ├── salesApi.ts
│       ├── billingApi.ts
│       └── accountingApi.ts
│
├── store/                     # Zustand (état client uniquement)
│   ├── authStore.ts           # session: accessToken, refreshToken, user, permissions (persist)
│   └── uiStore.ts             # sidebarCollapsed, theme, locale
│
├── hooks/
│   ├── useAuth.ts             # login/logout/refresh, exposition session
│   ├── usePermissions.ts      # liste permissions de la session
│   ├── useCan.ts              # can("recipe.create") → bool (RBAC UI)
│   ├── usePagination.ts       # page/limit depuis l'API
│   └── useFilteredTable.ts    # recherche + filtres + tri
│
├── lib/
│   ├── http.ts                # wrapper fetch, base URL depuis NEXT_PUBLIC_API_URL
│   ├── auth.ts                # getAccessToken/setTokens/clearTokens, refresh flow
│   ├── error.ts               # parse ApiError → message utilisateur (fr)
│   ├── format.ts              # moneyFCFA(), formatDate(), formatQty()
│   └── rbac.ts                # helpers permissions (includes)
│
├── types/
│   ├── api.ts                 # ApiResponse<T>, ApiError, Paginated<T>
│   ├── auth.ts                # User, Role, LoginResponse
│   └── models.ts              # Product, RawMaterial, Supplier, PurchaseOrder,
│                              #   StockBatch, Recipe, … (générés depuis doc API)
│
├── components/
│   ├── ui/                    # shadcn/ui (button, table, input, dialog,
│   │                          #   select, badge, card, sonner, …)
│   ├── layout/                # Sidebar, Topbar, Breadcrumbs, NavItem
│   └── shared/                # DataTable, PageHeader, StatusBadge, EmptyState,
│                              #   ConfirmDialog, KpiCard, FilterBar
│
├── components.json            # config shadcn/ui (déjà présent)
├── tailwind.config.ts
├── next.config.ts
└── tsconfig.json
```

### 3.2 Client API (`lib/http.ts` + `services/api/baseQuery.ts`)

- `NEXT_PUBLIC_API_URL` (défaut `http://localhost:5000/api/v1`).
- `baseQuery` utilise `fetch` ; injecte `Authorization: Bearer <accessToken>` depuis `authStore`.
- **Interception 401** : si réponse `401 INVALID_CREDENTIALS` / `INVALID_REFRESH_TOKEN` / token expiré → tente `POST /auth/refresh` avec le refresh token → réécrit les tokens dans `authStore` → **retry** la requête originale une fois. Échec → déconnexion (clear tokens + redirect `/login`).
- **Format homogène** : `transformResponse` retourne `data` ; `transformErrorResponse` / `queryFn` lève un objet `ApiError {code, message, details}` normalisé (`lib/error.ts`) pour affichage via `sonner` (toast) et `error.tsx`.
- `Paginated<T>` : `{ items: T[]; page: number; limit: number; total: number }`.

### 3.3 RTK Query slices (exemples)

- `authApi` : `login`, `refresh`, `logout`, `changePassword`, `getMe`.
- `referencesApi` (tag `Reference`) : `getProducts`, `createProduct`, `updateProduct`, `reactivateProduct`, idem `rawMaterials`, `productCategories`, `rawMaterialCategories`, `units`.
- `purchasingApi` (tags `Supplier`, `PurchaseOrder`, `GoodsReceipt`) : `getSuppliers`, `createSupplier`, `updateSupplier`, `getPurchaseOrders`, `createPurchaseOrder`, `updatePurchaseOrder`, `sendPurchaseOrder`, `cancelPurchaseOrder`, `getGoodsReceipts`, `createGoodsReceipt`.
- `stockApi` (tags `Location`, `Batch`, `Material`, `Adjustment`, `Inventory`) : `getLocations`, `getBatches`, `getBatchMovements`, `getMaterials`, `getFefoLots`, `getAdjustments`, `createAdjustment`, `validateAdjustment`, `cancelAdjustment`, `getInventories`, `createInventory`, `completeInventory`, `validateInventory`.
- `recipesApi` (tag `Recipe`) : `getRecipes`, `createRecipe`, `getRecipe`, `updateRecipe`, `publishRecipe`, `createVersion`, `getRequirements`, `getAvailability`.
- `productionApi`, `traceabilityApi`, `qualityApi`, `salesApi`, `billingApi`, `accountingApi` : mêmes patterns, branchés sur les API jalons 6-11 (noms d'endpoints au §5).

### 3.4 État Zustand (`store/`)

- `authStore` : `{ accessToken, refreshToken, user, permissions, setSession, clear }`, persisté dans `localStorage` (clé `gestboulan.session`). Source de vérité **UI** uniquement ; chaque requête sensible est revalidée par le backend (403 → toast + retour).
- `uiStore` : `{ sidebarCollapsed, theme:'light'|'dark', locale:'fr' }`, persisté.

---

## 4. Authentification & RBAC UI

- **Page login** (`(auth)/login`) : formulaire `{identifier, password}` → `authApi.login` → stockage tokens + `getMe` (remplit `user` + `permissions`) → redirection vers `/dashboard`. Gestion erreurs `INVALID_CREDENTIALS`, `ACCOUNT_DISABLED`.
- **AuthGate** (dans `(dashboard)/layout.tsx`) : si pas de session valide → redirect `/login`. Vérifie présence token ; le rafraîchissement est géré en requête (baseQuery). **Jamais** source d'autorité : toute 403 renvoyée par le backend est respectée.
- **Garde de routes** : les segments `(dashboard)/*` sont protégés côté client (pas de flash de contenu sensible) ; le backend reste autorité finale.
- **Menu/nav conditionnel** : `Sidebar` construit la liste des `NavItem` en filtrant selon `useCan()` (ex. `purchase.validate`, `recipe.create`). Un rôle `admin`/`directeur` voit tout ; un `magasinier` voit Achats/Stock/Référentiels matières ; un `opérateur` voit en lecture seule.
- **Profil** (`/account`) : affichage identité + rôles + **changement mot de passe** (`authApi.changePassword`, erreurs `INVALID_CURRENT_PASSWORD`, validation 422).
- **Déconnexion** : `authApi.logout` (révoque refresh) + `authStore.clear()`.

---

## 5. Par module

> RBAC : permissions au format `module.action` (ex. `recipe.create`). Les écrans listent les permissions requises ; l'UI masque les actions sans permission, le backend fait autorité.

### 5.1 Référentiels (`features/references`, routes `/references/*`)
- **Écrans** : liste paginée Produits (`/references/products`), Matières premières (`/references/raw-materials`), Catégories (`/references/categories`), Unités (`/references/units`). Chaque liste = `DataTable` + `FilterBar` (recherche `search`, filtre `is_active`) + formulaire création/édition (`ProductForm` : référence unique, `is_finished`, `prix_vente`/`prix_achat`, `stock_min`, catégorie, unité) + écran détail + action soft-delete / réactivation (`POST /{id}/reactivate`).
- **Graphs** : répartition produits/matières par catégorie (Recharts `PieChart`) ; alertes stock mini (mini-graphe `BarChart` sur `stock_min` vs solde).
- **RBAC** : `product.*`, `raw_material.*`, `product_category.*`, `raw_material_category.*`, `unit.*`. Admin + responsable_production (produits/catégories), magasinier (matières/unités), opérateur (lecture).

### 5.2 Achats (`features/purchasing`, routes `/purchases/*`)
- **Fournisseurs** (`/purchases/suppliers`) : `SuppliersTable` + `SupplierForm` (code unique, nom, email, tél, adresse, contacts) + détail.
- **Bons de commande** (`/purchases/purchase-orders`) : `PurchaseOrdersTable` (statut `draft/sent/received/cancelled`, réf `ACH-YYYYMMDD-XXXX`) + `PurchaseOrderForm` (fournisseur, lignes `{matière, qty, prix}`) + détail avec items + actions `send` (`POST /{id}/send`, permission `purchase.validate`) / `cancel` (`POST /{id}/cancel`). Modifiable seulement en `draft`.
- **Réceptions** (`/purchases/goods-receipts`) : `GoodsReceiptsTable` (réf `REC-...`) + `ReceiptForm` (commande `sent`, lignes `{article, qty reçue, condition}`) → crée mouvement stock auto (backend).
- **Graphs** : montant des commandes par fournisseur/`status` (`BarChart`) ; tendance des réceptions dans le temps (`LineChart`).
- **RBAC** : `supplier.*`, `purchase.*`, `receipt.*`. Magasinier (CRUD), directeur (validate `/send`), responsable_production (lecture).

### 5.3 Stock (`features/stock`, routes `/stock/*`)
- **Emplacements** (`/stock/locations`) : `StockLocationsTable` + formulaire (site/entrepôt/zone) ; emplacement « Défaut / Usine principale » seeded non supprimable.
- **Lots** (`/stock/batches`) : `BatchesTable` (réf `LOT-...`, matière, emplacement, date expiration, fournisseur, `blocked`) + détail + `/stock/batches/{id}/movements` (historique `StockMovement`).
- **Matières (solde)** (`/stock/materials`) : `MaterialsTable` = solde global par matière (`material_stock`), dispo (`material_available`).
- **Ajustements** (`/stock/adjustments`) : `AdjustmentsTable` (draft→validated) + `AdjustmentForm` (lignes, effet au `validate`).
- **Inventaires** (`/stock/inventories`) : `InventoriesTable` (book/count/variance) + `InventoryForm` (comptage → `complete` → `validate`).
- **Graphs** : **FEFO** (`getFefoLots`) en `BarChart` (qty par lot trié par date expiration) ; Gauge/Bar d'alertes de péremption ; évolution des mouvements (`LineChart` in/out).
- **RBAC** : `stock.*`. Magasinier (lecture + mouvements + ajustement + inventaire), resp_prod (lecture), admin (tout).

### 5.4 Recettes (`features/recipes`, routes `/recipes`, `/recipes/[id]`)
- **Liste** (`/recipes`) : `RecipesTable` (code, produit cible, statut version current) + recherche.
- **Détail/édition** (`/recipes/[id]`) : `RecipeForm` (en-tête + `RecipeVersion` : `yield_qty`, temps, température, instructions, `ingredients[]` `{matière, qty, loss_pct}`) + `VersionTimeline` + actions `publish` (`POST /{id}/publish`, `recipe.version`), `createVersion` (`POST /{id}/versions`). Édition crée une nouvelle draft (immutabilité des versions `current`/`archived`).
- **Moteur de besoins** : `RequirementsPanel` → `POST /{id}/requirements` `{target_qty}` → liste `{reference, label, unit, quantity}` ; `POST /{id}/availability` → statut `ok|insufficient` + `shortfall`.
- **Graphs** : répartition des ingrédients d'une recette (`PieChart` par masse) ; couverture stock vs besoins (`BarChart` needed/available).
- **RBAC** : `recipe.read/create/update/version`. Responsable_production (tout), opérateur/directeur (lecture).

### 5.5 Production (`features/production`, routes `/production/*`) — backend jalon 6
- **Ordres de fabrication** (`/production/orders`) : `ProductionOrdersTable` (statut draft/in_progress/done/cancelled, produit cible, recette figée via `version`) + `OFCreateWizard` (produit → quantité → recette + `compute_requirements` auto → vérification matières → validation). Consommation des lots via `material_stock` (backend anti-stock-négatif).
- **Planning** (`/production/schedule`) : `ScheduleGantt` (Recharts ou timeline) des OF par date/ressource.
- **Graphs** : capacité produite par jour (`BarChart`) ; taux de complétion des OF (`LineChart`).
- **RBAC** : `production.*`. Responsable_production (tout), opérateur (exécution/lecture), magasinier (lecture).

### 5.6 Traçabilité (`features/traceability`, route `/traceability`) — backend jalon 7
- **Écrans** : `LotHistory` (saisie réf lot → arbre amont/aval : réception → consommation → produit fini) ; `MovementTimeline` par entité.
- **Graphs** : flux de lots dans le temps (`Sankey`/`LineChart`) ; répartition des mouvements par type.
- **RBAC** : `traceability.read`. Qualiticien + responsable_production + admin.

### 5.7 Qualité (`features/quality`, route `/quality`) — backend jalon 8
- **Écrans** : `ControlsTable` (contrôles sur lots/produits, statut conforme/non-conforme) ; `NonConformanceForm` (création d'une NC liée à un lot) ; alertes sur lots `blocked`.
- **Graphs** : taux de conformité dans le temps (`LineChart`) ; répartition des NC par motif (`PieChart`).
- **RBAC** : `quality.*`. Qualiticien (tout), responsable_production (lecture/action), admin.

### 5.8 Ventes (`features/sales`, routes `/sales/*`) — backend jalon 9
- **Clients** (`/sales/customers`) : `CustomersTable` + formulaire.
- **Commandes** (`/sales/orders`) : `SalesOrdersTable` + `SalesOrderForm` (client, lignes produits) ; statut draft/confirmed/delivered/invoiced.
- **Livraisons** (`/sales/deliveries`) : `DeliveriesTable` + `DeliveryForm` (prélèvement stock produits finis).
- **Graphs** : CA par client (`BarChart`) ; évolution des ventes (`LineChart`).
- **RBAC** : `sales.*`. Commercial (tout), comptable (lecture), directeur (validation).

### 5.9 Facturation (`features/billing`, routes `/billing/*`) — backend jalon 10
- **Factures** (`/billing/invoices`) : `InvoicesTable` (statut brouillon/émise/payée/annulée) + `InvoiceForm` (client, lignes depuis commande) + génération PDF (préparée §51).
- **Avoirs** (`/billing/credit-notes`) : `CreditNotesTable` + `CreditNoteForm` (lié à facture).
- **Graphs** : encours et retards de paiement (`BarChart`) ; revenus facturés par mois (`LineChart`).
- **RBAC** : `billing.*`. Comptable (tout), commercial (création), directeur (validation).

### 5.10 Comptabilité (`features/accounting`, routes `/accounting/*`) — backend jalon 11
- **Journal** (`/accounting/journal`) : `JournalTable` (écritures, comptes débit/crédit, équilibré) + saisie.
- **Trésorerie** (`/accounting/treasury`) : `TreasuryChart` (solde prévisionnel/réel par période).
- **Rapports** (`/accounting/reports`) : bilan, compte de résultat, grand livre (exports CSV/PDF préparés).
- **Graphs** : **trésorerie** (`AreaChart`/line), répartition des charges/produits (`PieChart`), balance par compte (`BarChart`).
- **RBAC** : `accounting.*`. Comptable (tout), directeur (lecture/validation), admin.

---

## 6. Design system

- **Tailwind CSS v4** + **shadcn/ui** (composants générés dans `components/ui/`) : `button`, `table`, `input`, `select`, `dialog`, `dropdown-menu`, `badge`, `card`, `tabs`, `sonner` (toasts), `form`, `calendar`, `popover`, `tooltip`.
- **Tokens cohérents** : définis dans `app/globals.css` (`@theme`) et `tailwind.config.ts` — palette industrielle sobre (gris ardoise + accent bleu/amarante), espacements, rayons, ombres. `dark mode` optionnel via `uiStore.theme` (class strategy).
- **Layout** : `Sidebar` repliable (icônes + libellés), `Topbar` (recherche globale, profil, notifications), `Breadcrumbs` auto depuis le segment de route.
- **Composants partagés** (`components/shared/`) : `DataTable` (pagination serveur, tri, sélection), `PageHeader` (titre + actions), `StatusBadge` (couleurs par statut), `FilterBar`, `ConfirmDialog`, `KpiCard`, `EmptyState`, `ErrorState`.
- **Responsive** : desktop/tablette (grille ≥ 768px) ; sidebar en overlay < 768px. Mobile natif exclu.
- **Formulaires** : validation côté client (zod + react-hook-form) + affichage des erreurs 422 (champ `details`) ; UX guidée (le système calcule ce qu'il peut : besoins recette, références auto).
- **Devise** : montants en FCFA (XAF) via `format.moneyFCFA()` ; quantités via `format.formatQty()` avec unité.
- **Accessibilité** : focus visibles, `aria-*` sur Dialog/Table, contrastes conformes.

---

## 7. Tests

- **Unitaires/composants** (Vitest + RTL) :
  - `lib/error.ts` (parsing `{success,error}`), `lib/auth.ts` (refresh flow), `lib/format.ts`.
  - `useCan` (RBAC UI), `DataTable` (pagination/tri), `ProductForm` / `PurchaseOrderForm` (validation + soumission), `StatusBadge`, `KpiCard`.
  - Slice RTK Query : mock `baseQuery` → vérifier unwrap `data` / lancement `ApiError`.
- **E2E** (Playwright) — smoke par module :
  - Auth : login admin → redirection dashboard → logout.
  - **1 CRUD par module** (11 scénarios) : ex. Produits (créer/éditer/supprimer), Fournisseurs, Bons de commande (send), Lots (FEFO), Recettes (publish + requirements), OF (créer + vérifier matières), Traçabilité (lot history), Qualité (NC), Clients+Commande, Facture (émettre), Comptabilité (écriture équilibrée).
  - Vérifie le **RBAC** : un utilisateur sans permission ne voit pas l'action / reçoit 403 géré.

---

## 8. Sécurité frontend

- **Aucune logique de sécurité côté client seule** : RBAC UI = confort ; le backend (`require_permission`) reste l'autorité unique. Toute 403 est traitée (toast + retour à la liste).
- **Tokens** : `access_token` (15 min) en mémoire (Zustand) ; `refresh_token` (7 j) en `localStorage` sécurisé (ou cookie httpOnly si proxy nginx ultérieur). Jamais de secret/expiration exposée dans l'URL ou les logs.
- **Pas de secrets** dans le code : `NEXT_PUBLIC_API_URL` uniquement ; clés sensibles côté backend uniquement.
- **Erreurs** : jamais de stack trace ni de message interne exposé (`lib/error.ts` affiche `message` métier français, loggue `code` côté dev uniquement).
- **CORS** : origines restreintes (`CORS_ORIGINS`) ; le frontend ne désactive jamais les vérifications.
- **Rate limiting** : le login est protégé côté backend (`Flask-Limiter`) ; l'UI affiche les messages `429`/`TOO_MANY_REQUESTS` si besoin.
- **CSRF/XSS** : requêtes JSON signées par Bearer ; échappement automatique React ; aucune `dangerouslySetInnerHTML` sur données utilisateur.
