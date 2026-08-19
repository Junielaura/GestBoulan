# Plan — Jalon 12 : Frontend (Next.js)

**Date :** 2026-08-13
**Branche :** `feature/erp-mvp`
**Dépend de :** jalons 1-11 (API backend)
**Stack :** Next.js 16 (App Router) + TypeScript + Tailwind 4 + shadcn/ui + RTK Query + Zustand + Recharts
**Méthode :** TDD par vague — chaque vague = slice RTK Query + pages + forms + tests.

## Objectif

Développer l'application web complète du ERP GestBoulan couvrant les 11 modules (auth/RBAC, référentiels, achats, stock, recettes, production, traçabilité, qualité, ventes, facturation, comptabilité) avec navigation RBAC, CRUD, tableaux paginés, formulaires validés, dashboards Recharts et design system cohérent. Le backend reste l'autorité de sécurité.

## Tâches TDD (par vague)

### 1. Fondations
- Scaffold Next 16 + TS strict + Tailwind 4 + shadcn/ui (`components/ui/*`), tokens `globals.css`/`tailwind.config.ts`.
- `app/layout.tsx` (providers : QueryClient, Theme, `Toaster` sonner), `app/page.tsx` (redirect).
- `lib/http.ts`, `lib/auth.ts`, `lib/error.ts`, `lib/format.ts`, `lib/rbac.ts`.
- `services/api/baseQuery.ts` (interception 401 → refresh → retry ; unwrap `{success,data}`), `services/api/index.ts`, `services/store.ts`.
- `store/authStore.ts` (Zustand persist), `store/uiStore.ts`.
- `types/{api,auth,models}.ts` (générés depuis doc API).
- `components/shared/*` (`DataTable`, `PageHeader`, `StatusBadge`, `FilterBar`, `ConfirmDialog`, `KpiCard`), `components/layout/*` (`Sidebar`, `Topbar`, `Breadcrumbs`, `NavItem`).
- Tests : `baseQuery` (refresh/retry), `error`, `format`.

### 2. Auth UI
- `(auth)/login`, `(dashboard)/layout.tsx` + `AuthGate`, `features/auth/*` (`useLoginForm`, `RoleGate`).
- `authApi` (login/refresh/logout/changePassword/getMe) ; `hooks/{useAuth,usePermissions,useCan}`.
- `/account` (profil + changement mot de passe), déconnexion.
- Tests RTL : login flow ; Playwright : auth smoke.

### 3. Référentiels UI
- `referencesApi` (products, raw-materials, categories, units) ; `features/references/*`.
- Routes `/references/*` (liste+form+détail+réactivation) ; graph Pie/Bar (catégories, alertes stock).

### 4. Achats UI
- `purchasingApi` (suppliers, purchase-orders + send/cancel, goods-receipts) ; `features/purchasing/*`.
- Routes `/purchases/*` ; `StatusBadge` draft/sent/received/cancelled ; graph montant/commandes.

### 5. Stock UI (+ FEFO)
- `stockApi` (locations, batches, movements, materials, adjustments, inventories, fefo) ; `features/stock/*`.
- Routes `/stock/*` ; `FefoChart` (BarChart lots par péremption) + évolution mouvements.

### 6. Recettes UI
- `recipesApi` (CRUD + publish + versions + requirements + availability) ; `features/recipes/*`.
- Routes `/recipes`, `/recipes/[id]` ; `VersionTimeline`, `RequirementsPanel` ; graph répartition ingrédients.

### 7. Production UI (jalon 6)
- `productionApi` (orders, lines, consume) ; `features/production/*`.
- `/production/orders` (`OFCreateWizard` : recette figée + `compute_requirements` + check dispo), `/production/schedule` (Gantt) ; graph capacité/complétion.

### 8. Traçabilité UI (jalon 7)
- `traceabilityApi` (lot history, movements) ; `/traceability` `LotHistory` + `MovementTimeline` ; graph flux.

### 9. Qualité UI (jalon 8)
- `qualityApi` (controls, non-conformances, alerts) ; `/quality` `ControlsTable` + `NonConformanceForm` ; graph conformité/NC.

### 10. Ventes UI (jalon 9)
- `salesApi` (customers, orders, deliveries) ; `/sales/*` ; graph CA/ventes.

### 11. Facturation UI (jalon 10)
- `billingApi` (invoices, credit-notes, payments) ; `/billing/*` ; graph encours/retards.

### 12. Comptabilité UI (jalon 11)
- `accountingApi` (journal, entries, accounts, treasury, reports) ; `/accounting/*` ; `TreasuryChart` (Area/line), bilan.

### 13. Tests
- Vitest/RTL : forms (Product/PurchaseOrder/Recipe), `useCan`, `DataTable`, slices.
- Playwright : auth + 1 CRUD par module (11 scénarios) + vérification RBAC (403 géré).

### 14. Docs
- `frontend/README.md` (install, `NEXT_PUBLIC_API_URL`, scripts) ; section « Frontend » dans `docs/ARCHITECTURE.md` ; cohérence avec specs/plans jalons 1-11.

## Critères de succès

- `next build` OK (TypeScript strict, lint propre).
- Auth fonctionnelle (login/refresh/profil/changement mot de passe) + navigation RBAC (menu conditionnel).
- Chaque module consultable/éditable selon permissions `module.action` ; le backend reste autorité (403 gérés).
- Au moins un smoke e2e Playwright par module (auth + 11 CRUD).
- Design system cohérent (Tailwind + shadcn/ui, responsive desktop/tablette, tokens partagés).
- Dashboards Recharts présents (FEFO stock, planning production, trésorerie comptable, CA ventes…).
- Aucune logique de sécurité côté client seule ; aucun secret dans le code frontend.
- l'application doit etre propre, sécurisée et avoir un style professionnel

