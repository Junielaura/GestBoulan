# Design : Connecter les nouveaux endpoints facturation/comptabilité au frontend

> **Thread choisi :** #2 suite à la conformité CRUD ERP backend (tickets `GET /billing/payments`, `POST /billing/supplier-invoices`, `GET /accounting/journal-entries`, `POST /journal-entries/:id/reverse`).
> **Approche adoptée :** A — intégration ciblée dans les écrans existants (cohérent avec `AppShell` / `DataTable` / `useApiList` / `useRouteGuard`).

## Contexte projet
- **Stack frontend** : Next.js 16 App Router, TypeScript, Tailwind 4, shadcn/ui, RTK Query (store) **mais** `billing`/`sales`/`accounting` utilisent le pattern `apiFetch` + `useApiList` + `useRouteGuard`. Le README mentionne Zustand/React-Router mais est obsolète → on suit le pattern **voisin** (`billing/page.tsx`, `accounting/page.tsx`).
- **Proxy API** : `next.config.ts` réécrit `/api/:path*` → `${BACKEND_URL}/api/v1/:path*` (default `http://localhost:5000`).
- **Auth** : JWT via `lib/auth-session` ; `useRouteGuard({ permission })` redirige `/auth/login` ou `/dashboard` selon les permissions utilisateur.
- **Nouveaux contrats backend** (vérifiés vivants) :
  - `GET /billing/payments?invoice_id=&page=&limit=` → `200 {items, total, page, limit}` (modèle `Payment`).
  - `POST /billing/supplier-invoices` body `{supplier_id, items[]}` → `201 Invoice` (`invoice_type="fournisseur"`).
  - `GET /accounting/journal-entries` → `200 {items, total, page, limit}`.
  - `POST /journal-entries/:id/reverse` → `201 JournalEntry` (`reversal_of_id`); `409 ALREADY_REVERSED | ENTRY_NOT_POSTED | ENTRY_NOT_CANCELLABLE`; `404 NOT_FOUND`.
- **Gestion d'erreurs** : `apiFetch` renvoie `{success:false, error?}` + `status?`. Le backend renvoie `error.code` (ex. `ALREADY_REVERSED`) mais `apiFetch` ne le propage pas aujourd'hui → on étend `ApiResponse` avec `code?: string` et on le lit pour les messages ciblés.

## Fonctionnalités (MVP)
1. **Liste des paiements** : écran `app/billing/payments/page.tsx` (ou onglet dans Facturation) listant `Payment[]` (référence, facture liée, montant, date, méthode). Permission `payment.read`.
2. **Factures fournisseurs** : écran `app/billing/supplier-invoices/page.tsx` listant `Invoice[]` de type `fournisseur` avec bouton "Créer" ouvrant un formulaire `{supplier_id, items[]}` + "Contre-passer" désactivé (hors scope ligne fournisseur). Permission `invoice.read` (list) / `invoice.create` (formulaire).
3. **Comptabilité — Écritures & contre-passation** : onglet "Écritures" dans `app/accounting/page.tsx` listant `JournalEntry[]` (filtre `status` ?) avec bouton "Contre-passer" sur les écritures `postee` → `409 ALREADY_REVERSED` affiché. Permission `accounting.read` (list) / `accounting.validate` (reverse).

## Architecture / modules
- `services/api/billingApi.ts` : ajouter `Payment`, `SupplierInvoiceCreatePayload` ; fonctions `getPayments`, `createSupplierInvoice`.
- `services/api/accountingApi.ts` : ajouter `getJournalEntries`, `reverseJournalEntry` (rester cohurent avec `createJournalEntry`/`postJournalEntry`/`cancelJournalEntry` existants).
- `lib/http.ts` : étendre `ApiResponse<T>` de `code?: string` + `status?: number` ; propager `status` depuis la réponse HTTP (pour brancher `409`). **Ne pas** lever sur 409 → laisser le caller choisir (form vs toast).
- Composants : réutiliser `DataTable` (supporte `loading`/`error`) ; `StatusBadge` couvre `payee`/`emise`/`en_retard`. Pas de composant nouveau.
- Navigation : ajouter les entrées menu dans `components/layout/AppShell` (ou `nav`) pour `Facturation > Paiements` et `Comptabilité > Écritures`. Priorité basse → on vérifie l’existence du menu; si absent, les écrans sont atteignables par URL directe.

## Data flow
1. Page → `useApiList<T>(fetcher)` → `api.getPayments({page,limit})`.
2. `apiFetch` → `/api/billing/payments` → rewrite → backend → renvoie paginé.
3. `unwrapPayload` extrait `items` → `data: Payment[]` affiché par `DataTable`.
4. Action "Contre-passer" → `accountingApi.reverseJournalEntry(id)` → si `res.success` OK, rafraîchir la liste (`useApiList.reload`) ; sinon afficher `res.code || res.error` en message inline.

## Gestion d'erreurs / 409
- Sur `reverse` : `409` → afficher inline « Cette écriture a déjà été contre-passée. » (code `ALREADY_REVERSED`), `ENTRY_NOT_POSTED`, `ENTRY_NOT_CANCELLABLE`. Pas de toast (scope #3) → inline `error` au-dessus du bouton.
- Sur `createSupplierInvoice` : `422`/`404` → inline.

## Tests (vitest + testing-library)
- `tests/lib/billingApi.test.ts` :
  - `getPayments` → parse `items` d'une réponse paginée `{items,total,page,limit}`.
  - `createSupplierInvoice` → POSTe `invoice_type:"fournisseur"`, `supplier_id` + `items`.
- `tests/lib/accountingApi.test.ts` :
  - `getJournalEntries` → parse `items`.
  - `reverseJournalEntry` → lance sur `success:false` + `code:"ALREADY_REVERSED"`.
- `tests/components/PaymentsPage.test.tsx` : rend la liste + guard `payment.read` redirige quand absent.

## Validation / build
- `npm run lint` (eslint) + `npx tsc --noEmit` (strict).
- Pas de `next build` full (léger) — mais on vérifie que les pages compilent.

## Hors-scope (déferrés)
- Toast global (thread #3).
- Pagination réelle (`useApiList` ne gère pas la pagination → load=100 comme voisin).
- Formulaire full "créer facture fournisseur" avec sélection fournisseur autocomplete.
- Zod validation (thread #4).
