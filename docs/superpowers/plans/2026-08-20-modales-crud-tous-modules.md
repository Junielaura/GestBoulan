# Modales CRUD sur tous les modules — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Étendre le socle CRUD (déjà appliqué au module Référentiels) aux 9 modules restants : Achats, Ventes, Stock, Production, Recettes, Qualité, Facturation, Comptabilité, Paramètres. Chaque écran obtient une modale de création/édition (« Ajouter … »), un bouton en haut à droite au-dessus du tableau, la pagination conservée, et les transitions de workflow via actions de ligne (avec `ConfirmDialog` / mini-formulaires).

**Architecture:** Approche **C — Extension du socle**. `ResourceCrudPage` (existant) est étendu : mode document (`config.document` → `DocumentFormDialog`), placement du bouton « Ajouter … » en haut à droite au-dessus du tableau (`actionsPlacement: "table"`), prop `embedded` (rendu sans `AppShell` pour les pages à onglets), actions workflow déclaratives (`workflowActions` via `createCrudApi.action()` + `childCreateActions` via `createCrudApi.createChild()`), `listAdapter` pour les endpoints qui renvoient des tableaux bruts. Les configs sont regroupées dans `services/crud/configs/` (un fichier par module). Cohérence avec `FormDialog`, `DataTable`, `ConfirmDialog`, `DetailPanel`, `ReferenceSelect` déjà en place.

**Tech Stack:** Next.js 16, TypeScript, Tailwind 4, RTK Query (`createCrudApi`), zod, vitest + testing-library (happy-dom). Backend Flask fournit déjà tous les endpoints (inventoriés ci-dessous). Proxy `/api/*` → `${BACKEND_URL}/api/v1/*`.

## Global Constraints
- Tests : `npx vitest run` (setup `vitest.setup.ts` + `happy-dom`, alias `@` → `frontend/`). Pattern de test : mock global `fetch` + mock `next/navigation` + `useAuth.setState` (voir `tests/components/PaymentsPage.test.tsx`).
- API via RTK Query (`createCrudApi`) ; toute mutation invalide `{type: tag, id: "LIST"}` + tag de l'entité.
- Erreurs inline dans la modale (pas de toast — thread dédié). 409 conflit version → `isConflictError` → message + refetch (pattern existant dans `ResourceCrudPage`).
- UI en français. Bouton « Ajouter … » en haut à droite **au-dessus du tableau**, pagination conservée (exigence utilisateur).
- Commits fréquents, TDD strict : test → fail → impl → pass → commit.
- Ne pas casser les tests existants (`FormDialog.test.tsx`, `PaymentsPage.test.tsx`, `schema.test.ts`, `DataTable.test.tsx`, `AccountingPage.test.tsx`, `SupplierInvoiceForm.test.tsx`).
- `npm run lint` + `npx tsc --noEmit` propres à la fin.

## File Structure
```
frontend/
  services/crud/
    types.ts                    [MODIFY] kinds, DocumentConfig, actionsPlacement, listAdapter, workflowActions, reference.source élargi
    crudApi.ts                  [MODIFY] action(), createChild(), listAdapter (transformResponse)
    schema.ts                   [MODIFY] ignorer kind:"lines"
    referenceConfigs.tsx        [MODIFY] ajouter actionsPlacement:"header" (rétrocompat)
    configs/                    [CREATE]
      purchasing.ts             suppliersConfig, purchaseOrdersConfig
      sales.ts                  customersConfig, salesOrdersConfig
      stock.ts                  stockLocationsConfig, stockAdjustmentsConfig, inventoriesConfig
      production.ts             workCentersConfig, productionOrdersConfig
      recipes.ts                recipesConfig
      quality.ts                qualityCriteriaConfig, qualityControlsConfig
      billing.ts                paymentMethodsConfig, invoicesConfig, creditNotesConfig
      accounting.ts             accountsConfig, fiscalYearsConfig, accountingPeriodsConfig, journalEntriesConfig
      settings.ts               usersConfig, rolesConfig
  components/shared/
    LineItemsEditor.tsx         [CREATE] grille de lignes réutilisable
    DocumentFormDialog.tsx      [CREATE] modale en-tête + lignes + totaux
    FormDialog.tsx              [MODIFY] rendu kind:"lines" + résolution reference → ReferenceSelect
    ResourceCrudPage.tsx        [MODIFY] mode document, actionsPlacement, embedded, workflowActions, childCreateActions, listAdapter
    ReferenceSelect.tsx         [MODIFY] SOURCE_MAP étendu + tolérance réponse tableau brut
  app/
    purchases/page.tsx          [MODIFY] onglets Commandes / Fournisseurs → ResourceCrudPage embedded
    sales/customers/page.tsx    [MODIFY] → ResourceCrudPage
    sales/orders/page.tsx       [MODIFY] → ResourceCrudPage
    stock/page.tsx              [MODIFY] onglets Emplacements / Ajustements / Inventaires
    production/page.tsx         [MODIFY] onglets Ordres / Postes de travail
    recipes/page.tsx            [MODIFY] → ResourceCrudPage
    quality/page.tsx            [MODIFY] onglets Critères / Contrôles
    billing/page.tsx            [MODIFY] onglets Factures / Avoirs / Moyens de paiement
    accounting/page.tsx         [MODIFY] onglets Plan comptable / Écritures / Exercices & périodes
    settings/page.tsx           [MODIFY] onglets Utilisateurs / Rôles
  tests/
    crud/types.test.ts          [CREATE] cohérence config (colonnes/champs/perms/workflowActions)
    components/LineItemsEditor.test.tsx  [CREATE]
    components/DocumentFormDialog.test.tsx [CREATE]
    components/ResourceCrudPage.test.tsx [CREATE] bouton « Ajouter … » en haut à droite, modale document
    services/configs.test.ts    [CREATE] un test par config (payload shape attendu)
```

## Backend inventory (déjà en place — référence pour les configs)

| Ressource | URL | GET | POST | PUT | DELETE | Actions POST |
|---|---|---|---|---|---|---|
| Fournisseurs | `/suppliers` | ✅ | ✅ | ✅ (`/suppliers/<id>`) | ✅ | `/reactivate` |
| Commandes fournisseurs | `/purchase-orders` | ✅ | ✅ | ✅ | — | `/send`, `/cancel` |
| Clients | `/sales/customers` | ✅ | ✅ | ✅ | ✅ | `/reactivate` |
| Commandes clients | `/sales/orders` | ✅ | ✅ | ✅ | — | `/validate`, `/reserve`, `/prepare`, `/ready`, `/ship`, `/cancel` |
| Emplacements | `/stock/locations` | ✅ | ✅ | — | — | — |
| Ajustements | `/stock/adjustments` | ✅ | ✅ | — | — | `/validate`, `/cancel` |
| Inventaires | `/stock/inventories` | ✅ | ✅ | — | — | `/complete`, `/validate` |
| Postes de travail | `/production/work-centers` | ✅ | ✅ | ✅ | — | — |
| Ordres de fabrication | `/production/orders` | ✅ | ✅ | ✅ | — | `/plan`, `/validate`, `/prepare`, `/start`, `/to-quality`, `/complete`, `/losses`, `/release`, `/cancel` |
| Recettes | `/recipes` | ✅ | ✅ | ✅ | — | `/publish`, `/versions` (createChild), `/requirements`, `/availability` |
| Critères qualité | `/quality/criteria` | ✅ | ✅ | ✅ | — | — |
| Contrôles qualité | `/quality/controls` | ✅ | ✅ | ✅(`/status`) | — | `/results` (createChild), `/finalize` |
| Moyens de paiement | `/billing/methods` | ✅ | ✅ | — | — | — |
| Factures | `/billing/invoices` | ✅ | ✅ | ✅ | — | `/issue`, `/cancel`, `/pay` (createChild) |
| Avoirs | `/billing/credit-notes` | ✅ | ✅ | — | — | — |
| Paiements | `/billing/payments` | ✅ | — | — | — | — (créés via `/invoices/<id>/pay`) |
| Comptes | `/accounting/accounts` | ✅ *(tableau brut)* | ✅ | — | — | — |
| Exercices | `/accounting/fiscal-years` | ✅ *(tableau brut)* | ✅ | — | — | — |
| Périodes | `/accounting/accounting-periods` | ✅ *(tableau brut)* | ✅ | — | — | `/close` |
| Écritures journal | `/accounting/journal-entries` | ✅ *(paginé)* | ✅ | — | — | `/post`, `/cancel`, `/reverse` |
| Utilisateurs | `/users` | ✅ | ✅ | ✅ | — | `/roles` (createChild), `/deactivate`, `/activate` |
| Rôles | `/roles` | ✅ *(tableau brut)* | — | — | — | — |

**Permissions autoritatives** (`backend/app/permissions/permissions.py`) : `supplier.read/create/update/delete`, `customer.read/create/update/delete/reactivate`, `stock.read`, `stock.location`, `stock.adjust`, `stock.inventory`, `purchase.read/create/update/validate`, `production.read/create/update/plan/validate/start/complete/cancel`, `recipe.read/create/update/version`, `quality.criterion.read/create/update`, `quality.control.read/create/finalize`, `quality.update`, `invoice.read/create/update/issue/cancel`, `credit_note.read/create`, `payment.read/create`, `accounting.read/create/validate`, `user.read/create/update/deactivate`, `role.read`.

---

## WAVE 1 — Socle (Tasks 1–7)

### Task 1: Types — extensions socle

**Files:**
- Modify: `services/crud/types.ts`
- Test: `tests/crud/types.test.ts`

**Interfaces:**
```typescript
export type CrudFormFieldKind =
  | "text" | "number" | "select" | "textarea" | "checkbox" | "date" | "currency"
  | "lines";                                    // nouveau

export type CrudReferenceSource =
  | "units" | "product-categories" | "raw-material-categories"
  | "suppliers" | "customers" | "products" | "raw-materials"
  | "work-centers" | "payment-methods" | "recipes" | "accounts";   // étendu

export interface CrudAction<T> {
  label: string;
  kind?: "default" | "destructive";
  perm?: string;
  visible?: (row: T) => boolean;                 // nouveau
  confirm?: {                                   // nouveau
    title: string;
    description: string;
    confirmText?: string;
    destructive?: boolean;
  };
  onClick: (row: T) => void;
}

export interface WorkflowAction<T> {            // nouveau
  action: string;                               // nom backend, ex. "send", "validate"
  label: string;
  kind?: "default" | "destructive";
  perm?: string;
  confirm?: CrudAction<T>["confirm"];
  visible?: (row: T) => boolean;
}

export interface ChildCreateAction<T> {         // nouveau
  path: string;                                 // ex. "results", "pay", "versions"
  label: string;
  perm?: string;
  dialogTitle: string;
  fields: CrudFormField[];                      // mini-formulaire du body
  defaultValues: () => Record<string, unknown>;
  visible?: (row: T) => boolean;
}

export interface DocumentConfig {               // nouveau (section 4.1 du design)
  lineLabel: string;                            // ex. "Ligne"
  lineFields: CrudFormField[];                  // colonnes de la grille
  getLines: (values: Record<string, unknown>) => Record<string, unknown>[];
  setLines: (values: Record<string, unknown>, lines: Record<string, unknown>[]) => void;
  computeTotals?: (lines: Record<string, unknown>[]) => { label: string; value: number }[];
}

export interface CrudResourceConfig<T, TCreate, TUpdate> {
  ...existing...
  actionsPlacement?: "header" | "table";        // "table" = bouton au-dessus du tableau (défaut des nouveaux modules)
  document?: DocumentConfig;                    // active le mode DocumentFormDialog
  listAdapter?: (data: unknown) => { items: T[]; total: number; page: number; limit: number };
  workflowActions?: WorkflowAction<T>[];
  childCreateActions?: ChildCreateAction<T>[];
  archiveable?: boolean;                        // défaut true ; false si pas de DELETE backend (emplacements, rôles, écritures…)
  editable?: boolean;                           // défaut true ; false si pas de PUT backend
}
```

- [ ] Write failing tests : types `kind:"lines"` accepté ; `reference.source` accepte `"suppliers"`, `"customers"`, `"accounts"` ; `actionsPlacement`/`document`/`workflowActions` présents sur `CrudResourceConfig`.
- [ ] Run → FAIL (types manquants).
- [ ] Implément.
- [ ] Run → PASS.
- [ ] Commit `feat(crud): étendre les types du socle (document, workflowActions, listAdapter, lines)`.

### Task 2: `createCrudApi` — `action`, `createChild`, `listAdapter`

**Files:**
- Modify: `services/crud/crudApi.ts`
- Test: `tests/crud/crudApi.test.ts` (nouveau)

**Interfaces:**
- `CrudApiConfig` gagne `listAdapter?: (data: unknown) => Paginated<T>`.
- `CrudApiHooks<T>` gagne :
  - `useActionMutation: MutationHook<T, { id: number | string; action: string; body?: Record<string, unknown> }>` → `POST {baseUrl}/{id}/{action}` (body optionnel), invalide `{type:tag,id:"LIST"}` + `{type:tag,id}`.
  - `useCreateChildMutation: MutationHook<T, { id: number | string; path: string; body: Record<string, unknown> }>` → `POST {baseUrl}/{id}/{path}`, invalide `LIST` + tag entité.
- Endpoint `List` : ajouter `transformResponse: (response) => (listAdapter ? listAdapter(response) : response)`.

- [ ] Write failing tests (store RTK réel + mock global `fetch` via `makeStore`/`Provider`) :
  - `useActionMutation` → POST `/stock/adjustments/7/validate`, invalide LIST (2e requête refetch).
  - `useCreateChildMutation` → POST `/recipes/3/versions` avec body, invalide LIST.
  - `listAdapter` : endpoint `/accounting/accounts` renvoyant `[ {...}, {...} ]` → `items:[...], total:2`.
- [ ] Run → FAIL.
- [ ] Implément.
- [ ] Run → PASS.
- [ ] Commit `feat(crudApi): action + createChild + listAdapter`.

### Task 3: `schema.ts` — ignorer `kind: "lines"`

**Files:**
- Modify: `services/crud/schema.ts`
- Test: `tests/crud/schema.test.ts` (étendre)

- [ ] Write failing test : `buildZodSchema` avec un champ `kind:"lines"` accepte un objet contenant `items: [...]` sans valider le contenu des lignes.
- [ ] Run → FAIL (le champ lines tombe sur `z.unknown()` → passe déjà ; adapter : s'assurer qu'un tableau est accepté et que `required` n'est pas appliqué).
- [ ] Implément : branche `if (field.kind === "lines") return z.array(z.record(z.unknown())).optional().default([])`.
- [ ] Run → PASS.
- [ ] Commit `feat(crud): schema ignore les lignes de document`.

### Task 4: `ReferenceSelect` — SOURCE_MAP étendu + réponse tableau brut

**Files:**
- Modify: `components/shared/ReferenceSelect.tsx`
- Test: `tests/components/ReferenceSelect.test.tsx` (nouveau)

**Interfaces:**
- `source: CrudReferenceSource` ; `SOURCE_MAP` étendu :
  `suppliers: "/suppliers"`, `customers: "/sales/customers"`, `products: "/products"`, `raw-materials: "/raw-materials"`, `work-centers: "/production/work-centers"`, `payment-methods: "/billing/methods"`, `recipes: "/recipes"`, `accounts: "/accounting/accounts"`.
- Tolérer deux formes de réponse : `{success:true, items:[...]}` (paginé) **ou** tableau brut `[...]` (accounts, roles) → normaliser en `items`.

- [ ] Write failing tests : charge `/sales/customers` et affiche les options ; charge `/accounting/accounts` (réponse tableau brut) et affiche les options.
- [ ] Run → FAIL.
- [ ] Implément.
- [ ] Run → PASS.
- [ ] Commit `feat(ReferenceSelect): sources étendues + réponse tableau brut`.

### Task 5: `LineItemsEditor` — grille de lignes réutilisable

**Files:**
- Create: `components/shared/LineItemsEditor.tsx`
- Test: `tests/components/LineItemsEditor.test.tsx`

**Interfaces:**
```typescript
interface LineItemsEditorProps {
  lines: Record<string, unknown>[];
  fields: CrudFormField[];                       // colonnes (name/label/kind)
  emptyLine: () => Record<string, unknown>;
  onChange: (lines: Record<string, unknown>[]) => void;
  computeTotals?: (lines: Record<string, unknown>[]) => { label: string; value: number }[];
}
```
Rendu : tableau avec en-têtes = `fields[].label`, une ligne par entrée avec input par champ (réutiliser la logique de `FieldInput` de `FormDialog`, extraite dans `components/shared/FormFieldInput.tsx` pour être partagée), bouton « + Ajouter une ligne », bouton retirer par ligne, pied de tableau avec les totaux (`computeTotals`).

- [ ] Write failing tests : affiche une ligne vide initiale ; « Ajouter une ligne » ajoute une ligne ; retirer supprime ; `computeTotals` affiche la somme.
- [ ] Run → FAIL.
- [ ] Implément (extraire `FormFieldInput` partagé).
- [ ] Run → PASS.
- [ ] Commit `feat(LineItemsEditor): grille de lignes partagée`.

### Task 6: `DocumentFormDialog` — modale document

**Files:**
- Create: `components/shared/DocumentFormDialog.tsx`
- Test: `tests/components/DocumentFormDialog.test.tsx`

**Interfaces:**
```typescript
interface DocumentFormDialogProps<T> {
  state: FormDialogState<T>;
  title: string;
  headerFields: CrudFormField[];                 // champs en-tête (hors "lines")
  initialValues: Record<string, unknown>;
  document: DocumentConfig;
  onClose: () => void;
  onSubmit: (values: Record<string, unknown>) => Promise<void> | void;
  submitting?: boolean;
  error?: string | null;
}
```
Rendu : reprend le style `FormDialog` (overlay, header avec titre + fermeture, zone erreur inline) ; en-tête = champs ; zone « Lignes » = `LineItemsEditor` liée à `values` via `document.getLines`/`document.setLines` ; totaux via `document.computeTotals` ; boutons Annuler / Enregistrer.

- [ ] Write failing tests : rend les champs en-tête + la grille ; ajoute une ligne et vérifie que `onSubmit` reçoit `items` bien formées via `getLines/setLines` ; affiche le total calculé ; affiche l'erreur inline.
- [ ] Run → FAIL.
- [ ] Implément.
- [ ] Run → PASS.
- [ ] Commit `feat(DocumentFormDialog): modale document à lignes`.

### Task 7: `ResourceCrudPage` — mode document, placement bouton, embedded, workflows

**Files:**
- Modify: `components/shared/ResourceCrudPage.tsx`
- Modify: `components/shared/FormDialog.tsx` (rendu `kind:"lines"` + résolution `reference` → `ReferenceSelect`)
- Test: `tests/components/ResourceCrudPage.test.tsx` (nouveau) + `tests/components/FormDialog.test.tsx` (étendre)

**Décisions :**
- Nouvelle prop `embedded?: boolean` : quand `true`, ne rend **pas** `<AppShell>` (pour l'imbrication dans les pages à onglets) ; rend uniquement `FilterBar + bouton Ajouter + DataTable + modales`.
- `actionsPlacement: "table"` (défaut des nouveaux modules) : le bouton « Ajouter … » + `ExportButton` + pagination apparaissent dans une barre d'outils **au-dessus du tableau**, alignée à droite (structure : `<div className="flex items-center justify-between">` avec pagination à gauche ou à droite selon spec visuelle — exiger : bouton en haut à droite). `actionsPlacement: "header"` conserve le placement actuel dans `PageHeader` (Référentiels).
- Si `config.document` → ouvrir `DocumentFormDialog` (`headerFields = schema.create.fields.filter(f => f.kind !== "lines")`), payload = `{ ...values, [champLines]: document.getLines(values) }`.
- `workflowActions` : construites en actions de ligne ; si `confirm` → ouvrir `ConfirmDialog` avant de lancer `useActionMutation({id, action})` ; erreur workflow → message avec `error.code` (réutiliser `isConflictError` + message générique sinon).
- `childCreateActions` : ouvrent une mini `FormDialog` (champs + defaultValues) → `useCreateChildMutation({id, path, body})`.
- `archiveable: false` → masquer « Archiver / Réactiver » ; `editable: false` → masquer « Modifier ».
- Respecter `extraActions[].visible`.

- [ ] Write failing tests :
  - Rendu avec `actionsPlacement:"table"` : bouton « Ajouter … » au-dessus du tableau (ordre DOM), pagination conservée (`total` transmis à `DataTable`).
  - Mode document : clic « Ajouter » ouvre `DocumentFormDialog` ; soumission POST `/purchase-orders` avec `items` (mock fetch).
  - Workflow : ligne avec `workflowActions:[{action:"send"}]` → clic → `ConfirmDialog` → confirm → POST `/purchase-orders/5/send`.
  - `embedded` : pas de `<nav>`/`AppShell` rendu.
  - `archiveable:false` : pas d'action « Archiver ».
- [ ] Implément `FormDialog` : branche `kind:"lines"` → `LineItemsEditor` ; branche `field.reference` → `ReferenceSelect` (au lieu du select `options`).
- [ ] Run → PASS (vérifier non-régression `FormDialog.test.tsx`).
- [ ] Commit `feat(ResourceCrudPage): mode document + bouton au-dessus du tableau + embedded + workflows`.

---

## WAVE 2 — Configs entités simples (Tasks 8–16)

> Chaque Task = 1 fichier de configs + tests de cohérence (`tests/services/configs.test.ts`) + branchement page. TDD : test config → impl config → brancher la page → test page.

### Task 8: `configs/purchasing.ts` — `suppliersConfig`

**Files:**
- Create: `services/crud/configs/purchasing.ts`
- Modify: `app/purchases/page.tsx` (onglet Fournisseurs → `<ResourceCrudPage config={suppliersConfig} embedded />`)
- Test: `tests/services/configs.test.ts`

**Config :** resource `suppliers`, tag `Supplier`, perms `supplier.read/create/update/delete`, `actionsPlacement:"table"`. Colonnes : `code`, `name`, `email`, `phone`, `is_active` (status). Champs create/update : `code` (text, req), `name` (text, req), `email` (text), `phone` (text), `address` (textarea). Payload attendu : `{code, name, email, phone, address}`.

- [ ] Write failing test : config `suppliersConfig` → `resource==="suppliers"`, perms correctes, champs create mappent `defaultValues`.
- [ ] Implément config.
- [ ] Brancher page (remplacer `SuppliersTab` par `ResourceCrudPage embedded` ; conserver le conteneur d'onglets).
- [ ] Write test page : onglet Fournisseurs rend la table + bouton « Ajouter ».
- [ ] Run → PASS. Commit `feat(purchases): fournisseurs en CRUD socle`.

### Task 9: `configs/sales.ts` — `customersConfig`

**Files:**
- Create: `services/crud/configs/sales.ts`
- Modify: `app/sales/customers/page.tsx` → `<ResourceCrudPage config={customersConfig} />` (page autonome, AppShell conservé)
- Test: `tests/services/configs.test.ts`

**Config :** resource `sales/customers`, tag `Customer`, perms `customer.read/create/update/delete`, `actionsPlacement:"table"`, `rowClick:true`. Colonnes : `code`, `name`, `customer_type`, `email`, `phone`, `status` (status). Champs : `code`(req), `name`(req), `customer_type` (select : actif/inactif/suspendu), `email`, `phone`, `address`, `city`, `payment_terms`, `credit_limit` (currency). ATTENTION : baseUrl `sales/customers` → RTK `url: "/sales/customers"` (proxy `/api` OK). Ajouter `workflowActions` ? Non (reactivate déjà couvert par le socle via DELETE/reactivate).

- [ ] Write failing test : `resource==="sales/customers"`, payload create attendu.
- [ ] Implément config + brancher page.
- [ ] Run → PASS. Commit `feat(sales): clients en CRUD socle`.

### Task 10: `configs/stock.ts` — `stockLocationsConfig` + `stockAdjustmentsConfig` + `inventoriesConfig`

**Files:**
- Create: `services/crud/configs/stock.ts`
- Modify: `app/stock/page.tsx` → onglets Emplacements / Ajustements / Inventaires
- Test: `tests/services/configs.test.ts`

**Configs :**
- `stockLocationsConfig` : resource `stock/locations`, tag `StockLocation`, perms `stock.read`/`stock.location`/`stock.location`/`stock.location`, `archiveable:false`, `editable:false`, `actionsPlacement:"table"`. Champs : `code`(req), `label`(req), `site`, `warehouse`, `zone`, `is_default` (checkbox). Payload `{code,label,site,warehouse,zone,is_default}`.
- `stockAdjustmentsConfig` : resource `stock/adjustments`, tag `StockAdjustment`, perms `stock.read`/`stock.adjust`/`stock.adjust`/`stock.adjust`, `archiveable:false`, `editable:false`. Champs : `reason`(req, text), + **document** (lignes : `batch_id` number, `direction` select in/out, `quantity` number, `unit_cost` currency). `workflowActions`: `validate` (confirm), `cancel` (confirm, destructive). Payload create : `{reason, lines:[{batch_id,direction,quantity,unit_cost}]}`.
- `inventoriesConfig` : resource `stock/inventories`, tag `Inventory`, perms `stock.read`/`stock.inventory`/`stock.inventory`/`stock.inventory`, `archiveable:false`, `editable:false`. Champs : `location_id` (number). `workflowActions`: `complete` (confirm, nécessite body → via `childCreateActions`? non, action avec body : `useActionMutation({id, action:"complete", body:{lines}})`), `validate` (confirm). Simpler pour MVP : `inventoriesConfig` reste simple (create header) ; l'action `complete` est exposée mais le remplissage des lignes d'inventaire est **hors périmètre** (noté) → seule `validate` en workflowAction simple, `complete` masqué via `visible: () => false` sauf implémentation ultérieure.

- [ ] Write failing tests : 3 configs, perms/archiveable/payload attendus.
- [ ] Implément configs + brancher page (3 onglets).
- [ ] Run → PASS. Commit `feat(stock): emplacements/ajustements/inventaires en CRUD socle`.

### Task 11: `configs/production.ts` — `workCentersConfig`

**Files:**
- Create: `services/crud/configs/production.ts`
- Modify: `app/production/page.tsx` (onglet Postes de travail)
- Test: `tests/services/configs.test.ts`

**Config :** resource `production/work-centers`, tag `WorkCenter`, perms `production.read`/`production.create`/`production.update`/`production.update`, `archiveable:false`, `actionsPlacement:"table"`. Colonnes : `code`, `label`, `description`, `capacity_hours_per_day`, `status` (status). Champs : `code`(req), `label`(req), `description`(textarea), `capacity_hours_per_day`(number), `status`(select : actif/inactif/maintenance). Payload `{code,label,description,capacity_hours_per_day,status}`.

- [ ] Write failing test : config correcte + payload attendu.
- [ ] Implément + brancher page.
- [ ] Run → PASS. Commit `feat(production): postes de travail en CRUD socle`.

### Task 12: `configs/quality.ts` — `qualityCriteriaConfig`

**Files:**
- Create: `services/crud/configs/quality.ts`
- Modify: `app/quality/page.tsx` (onglet Critères)
- Test: `tests/services/configs.test.ts`

**Config :** resource `quality/criteria`, tag `QualityCriterion`, perms `quality.criterion.read/create/update/update`, `archiveable:false`, `actionsPlacement:"table"`. Colonnes : `code`, `label`, `target_type`, `category`, `criterion_type`, `value_min`, `value_max`, `unit`. Champs : `code`(req), `label`(req), `target_type`(select : recette/produit/lot… valeurs backend `_TARGET_TYPE_VALUES`), `category`(select `_CATEGORY_VALUES`), `criterion_type`(select `_CRITERION_TYPE_VALUES`), `value_min`(number), `value_max`(number), `unit`(text), `is_active`(checkbox). Payload `{code,label,target_type,category,criterion_type,value_min,value_max,unit,is_active}`.

- [ ] Write failing test : config + payload.
- [ ] Implément + brancher page.
- [ ] Run → PASS. Commit `feat(quality): critères en CRUD socle`.

### Task 13: `configs/billing.ts` — `paymentMethodsConfig`

**Files:**
- Create: `services/crud/configs/billing.ts`
- Modify: `app/billing/page.tsx` (onglet « Moyens de paiement »)
- Test: `tests/services/configs.test.ts`

**Config :** resource `billing/methods`, tag `PaymentMethod`, perms `payment.read`/`payment.create`/`payment.create`/`payment.create`, `archiveable:false`, `editable:false`, `actionsPlacement:"table"`. Colonnes : `code`, `label`, `is_active`. Champs : `code`(req), `label`(req), `is_active`(checkbox). Payload `{code,label,is_active}`.

- [ ] Write failing test : config + payload.
- [ ] Implément + ajouter l'onglet dans `billing/page.tsx`.
- [ ] Run → PASS. Commit `feat(billing): moyens de paiement en CRUD socle`.

### Task 14: `configs/accounting.ts` — `accountsConfig`, `fiscalYearsConfig`, `accountingPeriodsConfig`

**Files:**
- Create: `services/crud/configs/accounting.ts`
- Modify: `app/accounting/page.tsx` (onglets Plan comptable / Exercices / Périodes)
- Test: `tests/services/configs.test.ts`

**Configs :**
- `accountsConfig` : resource `accounting/accounts`, tag `Account`, perms `accounting.read`/`accounting.create`/`accounting.create`/`accounting.create`, `archiveable:false`, `editable:false`, **`listAdapter`** (réponse = tableau brut → `{items, total, page:1, limit:items.length}`), `actionsPlacement:"table"`. Colonnes : `code`, `name`, `account_type`, `description`. Champs : `code`(req), `name`(req), `account_type`(select : ACTIF/PASSIF/CHARGES/PRODUITS/SOLDES… selon enum backend), `description`(textarea), `is_active`(checkbox).
- `fiscalYearsConfig` : resource `accounting/fiscal-years`, tag `FiscalYear`, perms `accounting.read/create/create/create`, `archiveable:false`, `editable:false`, **`listAdapter`**. Colonnes : `code`, `name`, `start_date`(date), `end_date`(date), `status`(status). Champs : `code`(req), `name`(req), `start_date`(date req), `end_date`(date req), `status`(select ouverte/cloturee).
- `accountingPeriodsConfig` : resource `accounting/accounting-periods`, tag `AccountingPeriod`, perms `accounting.read/create/create/create`, `archiveable:false`, `editable:false`, **`listAdapter`**. Colonnes : `code`, `name`, `fiscal_year_id`, `number`, `start_date`, `end_date`, `status`. Champs : `code`(req), `name`(req), `fiscal_year_id`(number, éventuellement select depuis `fiscalYearsConfig` via une source dédiée à ajouter à `ReferenceSelect`), `number`(number), `start_date`(date), `end_date`(date).

- [ ] Write failing tests : 3 configs, `listAdapter` transforme `[...]` en paginé.
- [ ] Implément configs + brancher dans `accounting/page.tsx` (remplacer l'onglet accounts existant par `<ResourceCrudPage embedded>` ; conserver l'onglet Écritures existant tel quel dans ce wave).
- [ ] Run → PASS. Commit `feat(accounting): plan comptable, exercices, périodes en CRUD socle`.

### Task 15: `configs/settings.ts` — `usersConfig`, `rolesConfig`

**Files:**
- Create: `services/crud/configs/settings.ts`
- Modify: `app/settings/page.tsx` (onglets Utilisateurs / Rôles, en plus des sections Entreprise/Thème)
- Test: `tests/services/configs.test.ts`

**Configs :**
- `usersConfig` : resource `users`, tag `User`, perms `user.read`/`user.create`/`user.update`/`user.deactivate`, `archiveable:false`, `editable:true`, `actionsPlacement:"table"`. Colonnes : `username`, `email`, `full_name`, `is_active`(status). Champs create : `username`(req), `email`(req), `password`(text, req — type password), `full_name`, `role_codes`(select multi ? non supporté → simple select d'un rôle, mappé en `[value]` via `setLines`? non — décision : champ `role_codes` text simple pour MVP). `workflowActions`: `deactivate` (confirm, destructive, visible si `is_active`), `activate` (confirm, visible si `!is_active`). Payload create `{username,email,password,full_name,role_codes}`.
- `rolesConfig` : resource `roles`, tag `Role`, perms `role.read`, `creatable:false` (pas de POST backend), `archiveable:false`, `editable:false`, **`listAdapter`** (réponse = tableau brut). Colonnes : `code`, `name`, `description`. Pas de schéma create (valeur minimale : `schema.create.fields=[]`, bouton Ajouter masqué car perm create absente).

- [ ] Write failing tests : 2 configs, users payload + roles read-only + listAdapter.
- [ ] Implément configs + brancher dans `settings/page.tsx` (ajouter onglets, conserver sections existantes).
- [ ] Run → PASS. Commit `feat(settings): utilisateurs et rôles en CRUD socle`.

### Task 16: Navigation + vérification Wave 2

**Files:**
- Modify: `components/layout/AppShell.tsx` si des liens manquent (Ventes → Clients/Commandes, Stock, Production, etc. — vérifier le menu).
- Run: `npx vitest run`; `npx tsc --noEmit`; `npm run lint`.

- [ ] Vérifier le menu de navigation (`AppShell`) : toutes les pages atteignables ; ajouter sous-menus si la structure le permet (sinon issue notée).
- [ ] Run vitest → tout passe (nouveaux + régression).
- [ ] Run tsc + lint → clean.
- [ ] Commit `chore: navigation + vérification Wave 2`.

---

## WAVE 3 — Documents à lignes + workflows riches (Tasks 17–24)

### Task 17: `purchaseOrdersConfig` — document + send/cancel

**Files:**
- Modify: `services/crud/configs/purchasing.ts`
- Modify: `app/purchases/page.tsx` (onglet Commandes → `<ResourceCrudPage config={purchaseOrdersConfig} embedded />`)
- Test: `tests/services/configs.test.ts`

**Config :** resource `purchase-orders`, tag `PurchaseOrder`, perms `purchase.read`/`purchase.create`/`purchase.update`/`purchase.update`, `archiveable:false`, `editable:true`, `actionsPlacement:"table"`, `rowClick:true`, `document`. Colonnes : `reference`, `supplier_name` (accessor `s.supplier_name ?? '#'+s.supplier_id`), `status`(status), `delivered_qty`. Champs en-tête : `supplier_id`(select → reference source `"suppliers"`), `comment`(textarea). Champ `items` `kind:"lines"` (name `items`) : `raw_material_id`(select → `"raw-materials"`), `quantity`(number), `unit_price`(currency). `document = { lineLabel:"Ligne", lineFields:[...], getLines:(v)=>v.items, setLines:(v,l)=>{v.items=l}, computeTotals:(l)=>[{label:"Total", value: sum(qty*unit_price)}] }`. `workflowActions`: `send` (label « Envoyer », confirm), `cancel` (destructive, confirm, visible si status non annulé). Payload create `{supplier_id, comment, items}`.

- [ ] Write failing tests : payload attendu `{supplier_id, comment, items:[{raw_material_id,quantity,unit_price}]}` ; workflow `send` → POST `/purchase-orders/5/send` ; workflow `cancel` → POST `/purchase-orders/5/cancel`.
- [ ] Implément config + brancher page (remplacer l'onglet Commandes existant).
- [ ] Run → PASS. Commit `feat(purchases): commandes fournisseurs en document CRUD`.

### Task 18: `salesOrdersConfig` — document

**Files:**
- Modify: `services/crud/configs/sales.ts`
- Modify: `app/sales/orders/page.tsx` → `<ResourceCrudPage config={salesOrdersConfig} />`
- Test: `tests/services/configs.test.ts`

**Config :** resource `sales/orders`, tag `SalesOrder`, perms `sales.read`/`sales.create`/`sales.update`/`sales.update`, `archiveable:false`, `editable:true`, `actionsPlacement:"table"`, `rowClick:true`, `document`. Colonnes : `reference`, `customer_name`, `status`(status), `total_amount`(currency). Champs en-tête : `customer_id`(select → `"customers"`), `notes`(textarea), `reference`(text optionnel). Champ `items` `kind:"lines"` : `product_id`(select → `"products"`), `quantity`(number), `unit_price`(currency), `discount_percent`(number). `computeTotals` : sous-total + remise. Payload create `{customer_id, reference, status?, notes, items}`. Workflows sales (`validate/reserve/prepare/ready/ship/cancel`) : **hors périmètre** sauf `validate` simple ? Décision design : « — » → pas de workflowActions (noté hors périmètre).

- [ ] Write failing test : payload create + colonnes.
- [ ] Implément config + brancher page.
- [ ] Run → PASS. Commit `feat(sales): commandes clients en document CRUD`.

### Task 19: `recipesConfig` — document + publish + version (createChild)

**Files:**
- Modify: `services/crud/configs/recipes.ts` (nouveau fichier)
- Modify: `app/recipes/page.tsx` → `<ResourceCrudPage config={recipesConfig} />`
- Test: `tests/services/configs.test.ts`

**Config :** resource `recipes`, tag `Recipe`, perms `recipe.read`/`recipe.create`/`recipe.update`/`recipe.update`, `archiveable:false`, `editable:true`, `actionsPlacement:"table"`, `rowClick:true`, `document`. Colonnes : `code`, `product_id`, `label`, `yield_qty`, `status`. Champs en-tête : `code`(req), `product_id`(select → `"products"`), `label`, `yield_qty`(number), `prep_minutes`, `cook_minutes`, `temperature_c`, `instructions`(textarea). Champ `ingredients` `kind:"lines"` (name `ingredients`) : `raw_material_id`(select → `"raw-materials"`), `quantity`(number), `loss_pct`(number). `document.getLines`/`setLines` sur `v.ingredients`. `workflowActions`: `publish` (« Publier », confirm). `childCreateActions`: `versions` (« Nouvelle version », dialogTitle « Nouvelle version », fields = yield_qty/prep/cook/temperature/instructions + ingredients ? — version simple : champs texte, body `{yield_qty,...}` → POST `/recipes/{id}/versions`). Payload create `{code, product_id, label, yield_qty, prep_minutes, cook_minutes, temperature_c, instructions, ingredients}`.

- [ ] Write failing tests : payload create (ingredients) ; `publish` → POST `/recipes/4/publish` ; `versions` → POST `/recipes/4/versions` avec body.
- [ ] Implément config + brancher page.
- [ ] Run → PASS. Commit `feat(recipes): recettes en document CRUD (publish + version)`.

### Task 20: `productionOrdersConfig` — simple + workflow riche

**Files:**
- Modify: `services/crud/configs/production.ts`
- Modify: `app/production/page.tsx` (onglet Ordres)
- Test: `tests/services/configs.test.ts`

**Config :** resource `production/orders`, tag `ProductionOrder`, perms `production.read`/`production.create`/`production.update`/`production.update`, `archiveable:false`, `editable:true`, `actionsPlacement:"table"`, `rowClick:true`. **Pas de document** (le schéma backend n'a pas de lignes à la création). Colonnes : `reference`, `product_id`, `recipe_id`, `qty_prevue`, `status`, `date_planifiee`. Champs : `product_id`(select → `"products"`), `recipe_id`(select → `"recipes"`), `qty_prevue`(number), `work_center_id`(select → `"work-centers"`), `priority`(number), `date_planifiee`(date), `operateurs`(number), `notes`(textarea). `workflowActions` (visible selon `row.status`) : `plan` (Planifier), `validate` (Valider), `prepare` (Préparer), `start` (Démarrer), `to-quality` (Qualité), `complete` (Terminer), `release` (Libérer), `cancel` (Annuler, destructive, confirm). Payload create `{product_id, recipe_id, qty_prevue, work_center_id, priority, date_planifiee, operateurs, notes}`.

- [ ] Write failing tests : payload create ; chaque workflowAction déclenche `POST /production/orders/{id}/{action}` ; `visible` filtre par status.
- [ ] Implément config + brancher page.
- [ ] Run → PASS. Commit `feat(production): ordres de fabrication + workflow complet`.

### Task 21: `qualityControlsConfig` — header + results/finalize (createChild)

**Files:**
- Modify: `services/crud/configs/quality.ts`
- Modify: `app/quality/page.tsx` (onglet Contrôles)
- Test: `tests/services/configs.test.ts`

**Config :** resource `quality/controls`, tag `QualityControl`, perms `quality.control.read`/`quality.control.create`/`quality.update`/`quality.update`, `archiveable:false`, `editable:false`, `actionsPlacement:"table"`, `rowClick:true`. Colonnes : `id`, `target_type`, `batch_id`, `order_id`, `status`(status), `created_at`. Champs create : `target_type`(select), `batch_id`(number), `order_id`(number), `criterion_ids`(select multiple non supporté par le socle → un champ select simple pour un critère unique, noté limité MVP). `childCreateActions`: `results` (« Saisir résultats », dialogTitle, fields = `criterion_id`(number), `result`(select), `value`(text), `notes`(textarea), body → POST `/quality/controls/{id}/results`), `finalize` → non, finalize est une action sans body : `workflowActions: [{action:"finalize", label:"Finaliser", confirm}]`. Payload create `{target_type, batch_id, order_id, criterion_ids}`.

- [ ] Write failing tests : payload create ; `results` → POST `/quality/controls/6/results` avec body ; `finalize` → POST `/quality/controls/6/finalize`.
- [ ] Implément config + brancher page.
- [ ] Run → PASS. Commit `feat(quality): contrôles qualité (résultats + finalisation)`.

### Task 22: `invoicesConfig` — document + issue/cancel/pay

**Files:**
- Modify: `services/crud/configs/billing.ts`
- Modify: `app/billing/page.tsx` (onglet Factures → `<ResourceCrudPage config={invoicesConfig} embedded />`)
- Test: `tests/services/configs.test.ts`

**Config :** resource `billing/invoices`, tag `Invoice`, perms `invoice.read`/`invoice.create`/`invoice.update`/`invoice.update`, `archiveable:false`, `editable:true`, `actionsPlacement:"table"`, `rowClick:true`, `document`. Colonnes : `reference`, `invoice_type`, `issue_date`(date), `total_amount`(currency), `status`(status). Champs en-tête : `invoice_type`(select client/fournisseur), `customer_id`(select → `"customers"`), `supplier_id`(select → `"suppliers"`), `issue_date`(date), `due_date`(date), `discount_amount`(currency), `notes`(textarea). Champ `items` `kind:"lines"` : `description`(text req), `quantity`(number), `unit_price`(currency), `discount_percent`(number). `computeTotals` : sous-total + remise + total. `workflowActions`: `issue` (Émettre, confirm), `cancel` (Annuler, destructive, confirm). `childCreateActions`: `pay` (« Enregistrer paiement », fields = `payment_method_id`(select → `"payment-methods"`), `amount`(currency), `transaction_id`(text), `notes`(textarea) → POST `/billing/invoices/{id}/pay`). Payload create `{invoice_type, customer_id, supplier_id, status?, issue_date, due_date, discount_amount, notes, items}`.

- [ ] Write failing tests : payload create (items) ; `issue` → POST `/billing/invoices/8/issue` ; `pay` → POST `/billing/invoices/8/pay` avec body `{payment_method_id, amount}`.
- [ ] Implément config + brancher page (remplacer l'onglet Factures ; conserver Avoirs existant dans ce wave).
- [ ] Run → PASS. Commit `feat(billing): factures en document CRUD (émission, annulation, paiement)`.

### Task 23: `creditNotesConfig` — simple

**Files:**
- Modify: `services/crud/configs/billing.ts`
- Modify: `app/billing/page.tsx` (onglet Avoirs → `<ResourceCrudPage config={creditNotesConfig} embedded />`)
- Test: `tests/services/configs.test.ts`

**Config :** resource `billing/credit-notes`, tag `CreditNote`, perms `credit_note.read`/`credit_note.create`/`credit_note.create`/`credit_note.create`, `archiveable:false`, `editable:false`, `actionsPlacement:"table"`. **Pas de document** (schéma simple : `invoice_id`, `amount`, `reason`). Colonnes : `reference`, `invoice_id`, `amount`(currency), `issue_date`(date), `reason`. Champs : `invoice_id`(number), `amount`(currency), `reason`(textarea). Payload `{invoice_id, amount, reason}`.

- [ ] Write failing test : config + payload.
- [ ] Implément + brancher l'onglet.
- [ ] Run → PASS. Commit `feat(billing): avoirs en CRUD socle`.

### Task 24: `journalEntriesConfig` — document + post/cancel/reverse

**Files:**
- Modify: `services/crud/configs/accounting.ts`
- Modify: `app/accounting/page.tsx` (onglet Écritures → `<ResourceCrudPage config={journalEntriesConfig} embedded />` ; conserver l'action Contre-passer existante ? la remplacer par `workflowActions:[{action:"reverse",...},{action:"post"},{action:"cancel"}]` — la logique existante (`accountingApi.reverseJournalEntry` + message `ALREADY_REVERSED`) est absorbée par le socle : vérifier que le message d'erreur 409 avec code est affiché inline via `error.code`).
- Test: `tests/services/configs.test.ts`

**Config :** resource `accounting/journal-entries`, tag `JournalEntry`, perms `accounting.read`/`accounting.create`/`accounting.validate`/`accounting.validate`, `archiveable:false`, `editable:true`, `actionsPlacement:"table"`, `rowClick:true`, `document`. Colonnes (existantes) : `entry_number`, `journal_code`, `entry_date`, `status`(status), `total_debit`(currency), `total_credit`(currency). Champs en-tête : `journal_id`(number, éventuellement select via une source dédiée à ajouter à `ReferenceSelect`), `period_id`(number, éventuellement select depuis `accountingPeriodsConfig` via source dédiée), `description`(textarea), `entry_date`(date). Champ `lines` `kind:"lines"` (name `lines`) : `account_id`(select → `"accounts"`), `debit`(currency), `credit`(currency), `narration`(text). `computeTotals` : total débit + total crédit. `workflowActions`: `post` (Publier, confirm, visible si status `brouillon`), `cancel` (Annuler, visible si `brouillon`), `reverse` (Contre-passer, visible si `postee`). Payload create `{period_id, journal_id, description, entry_date, lines:[{account_id, debit, credit, narration}]}`.

- [ ] Write failing tests : payload create (lines) ; `reverse` → POST `/accounting/journal-entries/9/reverse` ; `post`/`cancel` visibles selon status ; erreur 409 `ALREADY_REVERSED` affichée inline.
- [ ] Implément config + brancher page (remplacer l'onglet Écritures).
- [ ] Run → PASS. Commit `feat(accounting): écritures journal en document CRUD (post, annulation, contre-passation)`.

---

## Verification finale
- `npx vitest run` → tout passe (nouveaux tests + régression complète existante).
- `npx tsc --noEmit` → clean.
- `npm run lint` → clean.
- Parcours manuel (si backend dispo) : créer/modifier/archiver/réactiver une entité simple (fournisseur, client, emplacement) ; créer un document à lignes (commande fournisseur, commande client, recette, facture, écriture) avec totaux ; déclencher des transitions workflow (envoyer, valider, publier, émettre, contre-passer) avec confirmations ; vérifier pagination + bouton « Ajouter … » en haut à droite au-dessus du tableau ; vérifier que les erreurs (409 conflit version, code workflow) s'affichent inline.

---

## Self-Review
1. **Spec coverage** : les 9 modules sont couverts (Achats, Ventes, Stock, Production, Recettes, Qualité, Facturation, Comptabilité, Paramètres), entités simples + documents à lignes, bouton « Ajouter … » en haut à droite au-dessus du tableau, pagination conservée, workflows via actions + ConfirmDialog, erreurs inline. Conforme à `2026-08-20-modales-crud-tous-modules-design.md` sections 3-8.
2. **Placeholders** : aucun placeholder ; chaque Task a fichiers, interfaces, étapes TDD et payload attendu (vérifiés contre les schémas backend : `PurchaseOrderCreateSchema` (items), `SalesOrderCreateSchema` (items), `InvoiceCreateSchema` (items), `RecipeCreateSchema` (ingredients), `JournalEntryCreate` (lines), `QualityControlCreateSchema` (criterion_ids), `CreditNoteCreateSchema` (simple)). Écarts volontaires notés : production order et credit-note = simples (schémas backend sans lignes) ; inventaire `complete` hors périmètre ; `criterion_ids` limité à un critère.
3. **Type consistency** : `CrudAction`/`WorkflowAction`/`ChildCreateAction`/`DocumentConfig` partagés entre Tasks 1, 5, 6, 7 et les configs ; `listAdapter` utilisé par Task 2 et 14/15 ; `useActionMutation`/`useCreateChildMutation` consommés par Tasks 7, 17, 19, 20, 21, 22, 24. `CrudResourceConfig` reste générique sur T/TCreate/TUpdate.
4. **Dépendances** : Wave 1 d'abord (Tasks 1-7) car tout en dépend ; Wave 2 configs simples (Tasks 8-16) indépendantes entre elles → parallélisable ; Wave 3 documents (Tasks 17-24) dépend du Wave 1 uniquement → parallélisable entre elles.
5. **Hors périmètre (noté)** : inventaires détaillés (lignes de comptage), workflow sales complet (validate/reserve/ship), multi-critères par contrôle, validation Zod complète, toast global, export PDF. Ces éléments restent dans les threads dédiés du backlog.