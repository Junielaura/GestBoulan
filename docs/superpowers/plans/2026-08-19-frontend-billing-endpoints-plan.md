# Frontend : Connexion endpoints facturation/comptabilité Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Brancher les nouveaux endpoints backend facturation/comptabilité (paiements, factures fournisseurs, écritures comptables + contre-passation) dans l'interface frontend existante, avec tests vitest.

**Architecture:** Ajouter les appels API (`billingApi`/`accountingApi`), étendre `apiFetch` pour exposer `error.code`, créer les écrans `app/billing/payments`, `app/billing/supplier-invoices` et l'onglet "Écritures" dans `app/accounting/page.tsx` avec action de contre-passation. Cohérence avec le pattern `apiFetch`+`useApiList`+`useRouteGuard`+`DataTable` déjà utilisé par `billing/page.tsx` et `accounting/page.tsx`.

**Tech Stack:** Next.js 16, TypeScript, vitest+testing-library, Tailwind 4, shadcn/ui. Tests unitaires API mockés + rendu composant. Proxy `/api/*` → `${BACKEND_URL}/api/v1/*`.

## Global Constraints
- Tests : `npx vitest run` (ou `npm run test` si défini) ; conftest frontend = `vitest.setup.ts` + `happy-dom`.
- API via `lib/http.ts` `apiFetch` (déjà en place ; on l'étend).
- Routes protégées par `useRouteGuard({ permission })`.
- Messages d'erreur inline (pas de toast — thread #3 dédié).
- Commits fréquents, TDD (test → fail → impl → pass → commit).

---

### Task 1: Expose `error.code` dans `apiFetch`

**Files:**
- Modify: `lib/http.ts`
- Test: `tests/lib/http.test.ts`

**Interfaces:**
- Modifie `ApiResponse<T>` pour ajouter `code?: string`.
- Propage `record.error.message`/`code` (backend AppError renvoie `{error:{code,message,details}}`).

- [ ] Write failing test : `apiFetch` renvoie `success:false`, `status:409`, `code:"ALREADY_REVERSED"`, `error:"Cette écriture a déjà été contre-passée."` pour une réponse 409 avec corps `{success:false,error:{code:"ALREADY_REVERSED",message:"..."}}`.
- [ ] Run → FAIL (code undefined).
- [ ] Implément: dans la branche `!response.ok`, extraire `code` depuis `record.error.code` (objet) ; ajouter `code` à l'objet retourné.
- [ ] Run → PASS.
- [ ] Commit `feat(http): exposer error.code dans apiFetch`.

### Task 2: API billing — `getPayments` + `createSupplierInvoice`

**Files:**
- Modify: `services/api/billingApi.ts`
- Test: `tests/lib/billingApi.test.ts`

**Interfaces:**
- `billingApi.getPayments(params?)` → `Promise<{items: Payment[], total, page, limit}>` (ne pas unwrap `items` car on veut `total` pour la pagination). ATTENTION : `apiFetch` unwrap `items` → on doit appeler l'endpoint et récupérer `total`. Solution : utiliser `fetch` directement pour ce endpoint paginé, OU faire un `apiFetch<{items:Payment[],total:number,page,limit}>` — mais `unwrapPayload` retire `items`. → On contourne en passant un paramètre `raw` ou en appelant `fetch` directement. Décision : helper `apiFetchRaw<T>` qui ne unwrap pas. Implémenté dans Task 2.

    **Correction de scope** (note dans spec) : `getInvoices` existant unwrap `items` et perd `total`. On laisse comme ça (hors scope) mais `getPayments` garde `total`.
- `billingApi.createSupplierInvoice(payload)` → POST `/billing/supplier-invoices` → `Promise<Invoice>`.
- Interfaces ajoutées : `Payment` (id, reference, invoice_id, amount, payment_date, payment_method_id, transaction_id, notes) ; `SupplierInvoiceCreatePayload` ({supplier_id, items}).

```typescript
export interface Payment {
  id: number;
  reference: string;
  invoice_id: number;
  payment_method_id: number;
  amount: number;
  payment_date: string;
  transaction_id: string | null;
  notes: string | null;
}
export interface SupplierInvoiceCreatePayload {
  supplier_id: number;
  items: Array<{ description: string; quantity: number; unit_price: number }>;
}
```

- [ ] Write failing tests (mock global `fetch`) :
  - `getPayments` → appelle `GET /api/billing/payments?limit=100`, parse `{items:[...], total}` (pas d'unwrap `items` perdu).
  - `createSupplierInvoice` → POST `/api/billing/supplier-invoices` avec `invoice_type:"fournisseur"` et `supplier_id`/`items`; renvoie l'objet invoice.
- [ ] Implément `apiFetchRaw<T>` (dans `lib/http.ts`) + `getPayments`/`createSupplierInvoice`.
- [ ] Run → PASS.
- [ ] Commit `feat(billingApi): getPayments + createSupplierInvoice + apiFetchRaw`.

### Task 3: API accounting — `getJournalEntries` + `reverseJournalEntry`

**Files:**
- Modify: `services/api/accountingApi.ts`
- Test: `tests/lib/accountingApi.test.ts`

**Interfaces:**
- `accountingApi.getJournalEntries(params?)` → `Promise<{items: JournalEntry[], total, page, limit}>` via `apiFetchRaw`.
- `accountingApi.reverseJournalEntry(entryId)` → POST `/accounting/journal-entries/:id/reverse` → `Promise<JournalEntry>`. Lève `Error(res.error)` sur `success:false` (le caller lit `code` via Task 2? non — `reverse` throw perd `code`). Décision : `reverseJournalEntry` renvoie `{success, code?, data}` au lieu de throw, pour que le composant affiche le bon message. Signature: `Promise<{success:boolean; code?:string; data?:JournalEntry; error?:string}>`.

- [ ] Write failing tests :
  - `getJournalEntries` → GET `/accounting/journal-entries`, parse `items`.
  - `reverseJournalEntry` (success) → 201, renvoie l'entrée.
  - `reverseJournalEntry` (409 already reversed) → `{success:false, code:"ALREADY_REVERSED"}`.
- [ ] Implément.
- [ ] Run → PASS.
- [ ] Commit `feat(accountingApi): getJournalEntries + reverseJournalEntry`.

### Task 4: Écran Paiements

**Files:**
- Create: `app/billing/payments/page.tsx`
- Test: `tests/components/PaymentsPage.test.tsx`

```typescript
const { allowed } = useRouteGuard({ permission: "payment.read" });
const { data, loading, error } = useApiList<Payment>(
  () => accountingApi... // non ; billingApi.getPaymentsRaw
);
const columns = [
  { key: "reference", header: "Référence", accessor: (p) => <code>{p.reference}</code> },
  { key: "invoice_id", header: "Facture n°", accessor: (p) => p.invoice_id },
  { key: "amount", header: "Montant", accessor: (p) => formatCurrency(p.amount) },
  { key: "payment_date", header: "Date", accessor: (p) => formatDate(p.payment_date,"short") },
];
```
- `useApiList` attend un fetcher `() => Promise<T[]>`. Mais `getPayments` renvoie paginé. Décision : créer `useApiListPaginated<T>(fetcher, {page,limit})` qui garde `total`. Implémenté localement dans le composant via `useState`.

- [ ] Write failing test : rend la page protégée `payment.read`; mock `billingApi.getPayments`; affiche 2 paiements.
- [ ] Implément le composant.
- [ ] Run → PASS.
- [ ] Commit `feat(billing): écran liste des paiements`.

### Task 5: Écran Factures fournisseurs

**Files:**
- Create: `app/billing/supplier-invoices/page.tsx` (list) — form dans un composant séparé `components/billing/SupplierInvoiceForm.tsx`.

```typescript
interface SupplierInvoiceFormProps {
  suppliers: Supplier[];
  onSubmit: (payload: SupplierInvoiceCreatePayload) => Promise<void>;
  loading?: boolean;
}
```
- Validation inline minimale (supplier_id défini, items non vide, quantity/price > 0) — zod full = thread #4.

- [ ] Write failing tests : formulaire désactive le submit tant que `supplier_id` vide ou items vide.
- [ ] Implément `SupplierInvoiceForm` + page liste + formulaire.
- [ ] Commit `feat(billing): écran factures fournisseurs (liste + création)`.

### Task 6: Onglet Écritures comptables + contre-passation

**Files:**
- Modify: `app/accounting/page.tsx` (ajouter onglet "Écritures")
- Create: `components/accounting/JournalEntriesTab.tsx` (ou inline).

```typescript
const fetcher = () => accountingApi.getJournalEntries({ page: 1, limit: 100 });
// colonnes: id, journal, date, status, montant total, debit/credit
// action "Contre-passer" sur lignes status === "postee"
const onReverse = async (id) => {
  const res = await reverseJournalEntry(id);
  if (!res.success) setError(res.code || res.error);
};
```

- [ ] Write failing tests : onglet rend les écritures; bouton "Contre-passer" disparait pour `brouillon`; click → appelle `reverseJournalEntry`; 409 `ALREADY_REVERSED` → message inline.
- [ ] Implément.
- [ ] Commit `feat(accounting): onglet écritures + contre-passation`.

### Task 7: Navigation + lint/build

**Files:**
- Modify: `components/layout/AppShell.tsx` (ou `nav`) si menu existe — ajouter `Facturation → Paiements`, `Facturation → Factures fournisseurs`, `Comptabilité → Écritures`.
- Run: `npm run lint`; `npx tsc --noEmit`.

- [ ] Si menu absent : noter en issue, les pages restent atteignables par URL.
- [ ] Run lint + tsc.
- [ ] Commit `chore: navigation + lint/nettoyage`.

### Verification finale
- `npx vitest run` → tout passe (nouveaux tests + régression du setup existant si possible).
- `npx tsc --noEmit` clean.

---

## Self-Review
1. **Spec coverage** : getPayments, createSupplierInvoice, getJournalEntries, reverseJournalEntry, écrans paiements/fournisseur/écritures, erreurs 409 inline. Tout couvert Tasks 1-6.
2. **Placeholders** : none — chaque Task a code/test/commands. La décision `apiFetchRaw` et `useApiListPaginated` sont explicitées avec alternatives.
3. **Type consistency** : `Payment`, `JournalEntry` (existant), `Invoice` (existant dans billingApi) partagés entre Tasks 2/3/4/6. `reverseJournalEntry` renvoie un résultat non-throwing pour garder `code` — cohérent dans Task 3 et Task 6.
4. **Note hors scope** : `getInvoices` perd `total` (unwrap) — laissé tel quel, hors scope (noté). Zod validation, toast, pagination réelle = threads #3/#4.

**GAP noté** : `useApiList<T>` force `T[]`; les nouveaux endpoints paginés retournent `{items,total}`. Solution apportée : `apiFetchRaw<T>` + gestion locale paginée dans les composants (Tasks 2 & 6). La cohérence avec `getInvoices` (déjà unwrap `items`) est acceptable pour le MVP.
