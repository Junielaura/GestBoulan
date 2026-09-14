# Design — Dashboards Ventes / Comptabilité / Production (approche B professionnelle)

**Date :** 2026-09-14
**Statut :** Approuvé par l'utilisateur (sections 1-3 validées en conversation)
**Contexte :** `/dashboard` affiche aujourd'hui 13 KpiCards dans une seule grille sans titres de
section (les commentaires `Ventes KPIs` / `Comptabilité KPIs` / `Production KPIs` sont invisibles
à l'écran). L'utilisateur voyait en plus un vieux build Docker (texte "Non-conformités" absent
du code actuel). Objectif : 3 pages dashboard par module + synthèse globale.

## 1. Architecture — routes + menu + RBAC

| Page | Route | Guard RBAC |
|------|-------|-----------|
| Synthèse globale (existante, allégée) | `/dashboard` | `useRouteGuard()` — tout utilisateur connecté |
| Dashboard Ventes | `/dashboard/ventes` | `useRouteGuard({ permission: "sales.read" })` |
| Dashboard Comptabilité | `/dashboard/comptabilite` | `useRouteGuard({ permission: "accounting.read" })` |
| Dashboard Production | `/dashboard/production` | `useRouteGuard({ permission: "production.read" })` |

- Slugs français, alignés sur les labels du menu sidebar.
- Sidebar (`components/layout/Sidebar.tsx`, `submenu` déjà supporté) : "Tableau de bord"
  devient menu parent avec 4 sous-items (Vue globale `/dashboard` perm `dashboard.read`,
  Ventes, Comptabilité, Production avec leurs perms). Filtrage par permission existant conservé.
- Accès direct sans permission → redirection `/dashboard` (comportement `useRouteGuard`).
- Cas voulu : ADMINISTRATEUR ne voit pas le sous-menu Comptabilité (ségrégation RBAC §7,
  `accounting.*` exclu pour ADMIN).
- Vérifier que `middleware.ts` couvre `/dashboard/*` (wildcard), sinon l'ajouter.

## 2. Contenu de chaque page + data flow

Composants réutilisés uniquement : `AppShell`, `PageHeader`, `KpiCard`, `useApiList`,
`apiFetchRaw` (pattern `.items`). Aucun nouvel endpoint backend.

| Page | KPI (cartes existantes déplacées) | Tableau récent | Alertes |
|------|-----------------------------------|----------------|---------|
| `/dashboard/ventes` | CA, Commandes livrées, En attente, Ticket moyen | 5 dernières commandes (réf, client, montant, statut → lien `/sales/orders`) | Commandes en attente |
| `/dashboard/comptabilite` | TVA collectée, Clients, Factures en retard, Écrits comptables + lettrage | Factures impayées/en retard (réf, échéance, montant → lien `/billing`) | Factures en retard, lettrage en attente |
| `/dashboard/production` | OF total, En production, Planifié, Budget annuel | OF en cours (réf, produit, qté, statut → lien `/production`) | OF en production |
| `/dashboard` synthèse | CA, Commandes en attente, Factures en retard, OF en production + 3 cartes-liens vers les dashboards modules | — | Toutes (existant) |

Data flow identique à l'actuel : `useApiList(fetchX)` → `salesApi.getOrders().items`,
`billingApi.getInvoices().items`, `productionApi.getOrders().items`. États
`loading`/`error` gérés par `KpiCard`.

## 3. Erreurs, tests, mise en service

- Erreurs : `KpiCard` reçoit `loading`/`error` ; tableaux affichent message vide explicite
  ("Aucune commande", etc.). Pas de page blanche si backend coupé (`useApiList`).
- Tests : `npx tsc --noEmit` + `npm run build` + contrôle manuel par rôle
  (admin voit tout sauf compta, commercial voit ventes, comptable voit compta).
  Aucun test backend ajouté (aucun endpoint ajouté).
- Mise en service : rebuild Docker (`docker compose up -d --build app`) + `flask seed-demo`,
  car l'écran actuel de l'utilisateur correspond à un vieux build.

## Hors scope (explicite)

- Pas de graphiques (recharts) — réservé à une future approche C.
- Pas de nouvel endpoint backend.
- Pas de modification du système d'auth `identifier` (username ou email).
