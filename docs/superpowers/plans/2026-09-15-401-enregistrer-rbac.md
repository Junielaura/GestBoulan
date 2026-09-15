# Fix 401 Enregistrer + matrice RBAC Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Faire fonctionner tous les boutons Enregistrer (refresh RTK auto) et aligner chaque perm frontend sur le `@require_permission` backend.

**Architecture:** `baseQueryWithReauth` dans `services/store.ts` (refresh + retry 1x, même pattern que `lib/http.ts`) ; corrections mécaniques de perms dans les configs CRUD ; ajout `role.delete` côté backend ; tests matrice RBAC + reauth.

**Tech Stack:** Next.js 16 + RTK Query, Flask + Flask-JWT-Extended, pytest, Vitest.

## Global Constraints

- Backend `backend/app/permissions/permissions.py` est la SOURCE DE VÉRITÉ ; frontend `frontend/lib/rbac.ts` DOIT rester synchronisé.
- TypeScript strict — pas de `any`, interfaces exhaustives.
- Tout passage CRUD par `ResourceCrudPage` avec `configs/`, pas de code inline.
- `archiveable: false` par défaut pour les entités workflow (OF, livraisons, contrôles qualité).
- Chaque `workflowActions` a un prédicat `visible: (row) => row.status === "X"`.
- JWT access 15min / refresh 7j ; RBAC `@require_permission` derrière `@jwt_required`.
- Un commit atomique par tâche.

---

### Task 1: baseQueryWithReauth dans services/store.ts

**Files:**
- Modify: `frontend/services/store.ts:1-57`
- Test: `frontend/services/store.reauth.test.ts` (create)

**Interfaces:**
- Consumes: `getAccessToken`, `getRefreshToken`, `setTokens`, `clearTokens` from `@/lib/auth-session`; `forceLogout` (existant, inchangé).
- Produces: `apiSlice` avec `baseQuery` = `baseQueryWithReauth` (même signature `BaseQueryFn`, drop-in) ; `forceLogout` inchangé pour les tâches suivantes.

- [ ] **Step 1: Write the failing test**

```ts
// frontend/services/store.reauth.test.ts
import { describe, it, expect, vi, beforeEach } from "vitest";

describe("baseQueryWithReauth", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("rejoue la requête après refresh sur 401", async () => {
    localStorage.setItem("token", "expired-access");
    localStorage.setItem("refresh_token", "valid-refresh");
    const { baseQueryWithReauth } = await import("./store");
    let calls = 0;
    const fakeBase = vi.fn(async () => {
      calls += 1;
      if (calls === 1) return { error: { status: 401, data: {} } };
      return { data: { ok: true } };
    });
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ access_token: "new-access" }), { status: 200 })
    );
    const result = await (baseQueryWithReauth as unknown as (
      bq: unknown
    ) => (a: unknown, api: unknown, extra: unknown) => Promise<unknown>)(fakeBase)(
      { url: "/recipes" },
      {},
      {}
    );
    expect(result).toEqual({ data: { ok: true } });
    expect(localStorage.getItem("token")).toBe("new-access");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && npx vitest run services/store.reauth.test.ts`
Expected: FAIL with "baseQueryWithReauth is not a function" / "does not provide an export".

- [ ] **Step 3: Write minimal implementation**

```ts
// frontend/services/store.ts — remplacer le baseQuery actuel
import {
  BaseQueryFn,
  FetchArgs,
  FetchBaseQueryError,
  fetchBaseQuery,
} from "@reduxjs/toolkit/query/react";

const rawBaseQuery = fetchBaseQuery({
  baseUrl: "/api",
  prepareHeaders: (headers) => {
    const token = getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
    return headers;
  },
});

let isRefreshing = false;
let waiters: Array<() => void> = [];

export const baseQueryWithReauth: BaseQueryFn<
  string | FetchArgs,
  unknown,
  FetchBaseQueryError
> = async (args, api, extraOptions) => {
  let result = await rawBaseQuery(args, api, extraOptions);
  if (result.error?.status !== 401) return result;

  if (!isRefreshing) {
    isRefreshing = true;
    const ok = await refreshAccessToken();
    isRefreshing = false;
    waiters.forEach((cb) => cb());
    waiters = [];
    if (!ok) {
      forceLogout();
      return result;
    }
  } else {
    await new Promise<void>((resolve) => waiters.push(resolve));
    if (!getAccessToken()) {
      forceLogout();
      return result;
    }
  }
  result = await rawBaseQuery(args, api, extraOptions);
  if (result.error?.status === 401) forceLogout();
  return result;
};

export const apiSlice = createApi({
  reducerPath: "api",
  baseQuery: baseQueryWithReauth,
  tagTypes: [],
  endpoints: () => ({}),
});
```

Conserver tel quel le reste du fichier (`makeStore`, `refreshAccessToken`, `forceLogout`).

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && npx vitest run services/store.reauth.test.ts`
Expected: PASS (1 passed).

- [ ] **Step 5: Run typecheck**

Run: `cd frontend && npm run typecheck`
Expected: PASS, zéro erreur.

- [ ] **Step 6: Commit**

```bash
git add frontend/services/store.ts frontend/services/store.reauth.test.ts
git commit -m "fix(auth): RTK baseQueryWithReauth + retry 401"
```

---

### Task 2: Messages 401/403/404 explicites dans lib/error.ts

**Files:**
- Modify: `frontend/lib/error.ts:29-53`
- Test: `frontend/lib/error.test.ts` (create ; vérifier qu'aucun fichier du même nom existe déjà — si oui, ajouter les cas au fichier existant)

**Interfaces:**
- Consumes: rien de nouveau.
- Produces: `extractApiError(err: unknown): string` enrichi + `extractRequiredPermission(err: unknown): string | null` utilisé par Task 8 (`ForbiddenState`).

- [ ] **Step 1: Write the failing test**

```ts
// frontend/lib/error.test.ts
import { describe, it, expect } from "vitest";
import { extractApiError, extractRequiredPermission } from "./error";

describe("extractApiError", () => {
  it("401 → session expirée", () => {
    expect(extractApiError({ status: 401, data: {} })).toBe(
      "Session expirée, reconnectez-vous."
    );
  });
  it("403 → permission manquante avec code backend", () => {
    expect(
      extractApiError({
        status: 403,
        data: { error: { code: "PERMISSION_DENIED", message: "Permission requise : sales.prepare" } },
      })
    ).toBe("Permission requise : sales.prepare");
  });
  it("404 → ressource introuvable", () => {
    expect(extractApiError({ status: 404, data: {} })).toBe("Ressource introuvable.");
  });
});

describe("extractRequiredPermission", () => {
  it("extrait le code après 'Permission requise : '", () => {
    expect(
      extractRequiredPermission({
        status: 403,
        data: { error: { message: "Permission requise : sales.prepare" } },
      })
    ).toBe("sales.prepare");
  });
  it("null sans message", () => {
    expect(extractRequiredPermission({ status: 403, data: {} })).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && npx vitest run lib/error.test.ts`
Expected: FAIL (export manquant / messages génériques `Erreur 401`).

- [ ] **Step 3: Write minimal implementation**

```ts
export const extractRequiredPermission = (err: unknown): string | null => {
  if (!err || typeof err !== "object") return null;
  const e = err as { data?: { error?: { message?: string } } };
  const message = e.data?.error?.message;
  if (typeof message !== "string") return null;
  const match = message.match(/Permission requise\s*:\s*([A-Za-z0-9_.]+)/);
  return match ? match[1] : null;
};
```

Et dans `extractApiError`, après les branches `data?.error?.message` / `code` / `data?.message` existantes, avant le `return Erreur ${status}` générique, insérer :

```ts
if (e.status === 401) return "Session expirée, reconnectez-vous.";
if (e.status === 404) return "Ressource introuvable.";
```

(403 garde le message backend `Permission requise : x` via la branche `data.error.message` déjà existante.)

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && npx vitest run lib/error.test.ts`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add frontend/lib/error.ts frontend/lib/error.test.ts
git commit -m "fix(ui): messages 401/403/404 explicites + extractRequiredPermission"
```

---

### Task 3: Fix select Lot qualité (batches → /stock/batches)

**Files:**
- Modify: `frontend/components/shared/ReferenceSelect.tsx:29`
- Test: manuel (Vitest existant si présent, sinon vérification manuelle décrite)

**Interfaces:**
- Consumes: backend `GET /stock/batches` (`backend/app/routes/stock.py:52`, perm `stock.read`).
- Produces: select Lot fonctionnel dans le dialogue Enregistrer contrôle qualité.

- [ ] **Step 1: Vérifier l'échec actuel**

Run: backend démarré + login, ouvrir la page Contrôles qualité → Nouveau contrôle → le select Lot affiche `Erreur 404`.
Alternative sans serveur : `rg '"batches": "/batches"' frontend/components/shared/ReferenceSelect.tsx` → 1 match (preuve du bug).

- [ ] **Step 2: Appliquer le fix (une ligne)**

```ts
batches: "/stock/batches",
```

Remplace `batches: "/batches",` ligne 29 de `frontend/components/shared/ReferenceSelect.tsx`.

- [ ] **Step 3: Vérifier**

Run: `cd frontend && npm run typecheck`
Expected: PASS.
Manuel : select Lot charge les lots (requête `/api/stock/batches?limit=100` → 200 si `stock.read`).

- [ ] **Step 4: Commit**

```bash
git add frontend/components/shared/ReferenceSelect.tsx
git commit -m "fix(quality): ReferenceSelect batches -> /stock/batches"
```

---

### Task 4: Aligner les perms workflow/frontend sur le backend

**Files:**
- Modify: `frontend/services/crud/configs/sales.tsx:90,167,185`
- Modify: `frontend/services/crud/configs/purchasing.tsx:141,183-184`
- Modify: `frontend/services/crud/configs/quality.tsx:179`
- Modify: `frontend/services/crud/configs/settings.tsx:78`
- Modify: `frontend/services/crud/configs/production.tsx:147,149-150`

**Interfaces:**
- Consumes: fixes Task 2 (messages d'erreur) pour vérification manuelle.
- Produces: chaque `perm` == `@require_permission` de la route appelée ; Task 9 teste la matrice.

Références backend (source de vérité) :
- `POST /sales/orders/{id}/ready` exige `sales.prepare` (`backend/app/routes/sales.py:136`)
- `POST /purchase-orders/{id}/send` exige `purchase.validate` (`backend/app/routes/purchasing.py:125`)
- `POST /purchase-orders/{id}/cancel` exige `purchase.update` (`backend/app/routes/purchasing.py:131`)
- `POST /sales/customers/{id}/reactivate` exige `customer.update` (`backend/app/routes/sales.py:70`)
- `POST /quality/controls/{id}/results` exige `quality.control.create` (`backend/app/routes/quality.py:98`)
- `POST /users/{id}/roles` exige `user.update` (`backend/app/routes/users.py:56`)
- `POST /production/orders/{id}/to-quality` exige `production.complete` (`backend/app/routes/production.py:103`)
- `POST /production/orders/{id}/losses` exige `production.complete` (`backend/app/routes/production.py:116`)
- `POST /production/orders/{id}/release` exige `production.validate` (`backend/app/routes/production.py:123`)

- [ ] **Step 1: sales.tsx — 3 edits**

```tsx
// ligne 90 : workflowActions customersConfig
{ action: "reactivate", label: "Réactiver", kind: "default", perm: "customer.update" },
// ligne 167 : salesOrdersConfig create fields customer_id reference
{ name: "customer_id", label: "Client", kind: "select", required: true, reference: { source: "sales/customers", labelKey: "label", valueKey: "id" } },
// ligne 185 : workflow ready
{ action: "ready", label: "Prête à expédier", kind: "default", perm: "sales.prepare", visible: (row) => row.status === "preparing", confirm: { title: "Marquer prête", description: "La commande est prête ?", confirmText: "Prête" } },
```

- [ ] **Step 2: purchasing.tsx — 2 edits**

```tsx
// perms purchaseOrdersConfig : archive purchase.cancel → purchase.update
perms: {
  read: "purchase.read",
  create: "purchase.create",
  update: "purchase.update",
  archive: "purchase.update",
},
// workflow send : perm purchase.send → purchase.validate
{ action: "send", label: "Envoyer", kind: "default", perm: "purchase.validate", visible: (row) => row.status === "draft", confirm: { title: "Envoyer la commande", description: "Confirmer l'envoi au fournisseur ?", confirmText: "Envoyer" } },
// workflow cancel : perm purchase.cancel → purchase.update (même objet, champ perm)
{ action: "cancel", label: "Annuler", kind: "destructive", perm: "purchase.update", visible: (row) => row.status === "draft", confirm: { title: "Annuler la commande", description: "Cette action est irréversible.", confirmText: "Annuler", destructive: true } },
```

- [ ] **Step 3: quality.tsx + settings.tsx + production.tsx**

```tsx
// quality.tsx childCreateActions results : perm quality.update → quality.control.create
perm: "quality.control.create",
// settings.tsx childCreateActions roles : perm user.roles → user.update
perm: "user.update",
// production.tsx to-quality : perm production.to_quality → production.complete
{ action: "to-quality", label: "Contrôle qualité", kind: "default", perm: "production.complete", visible: (row) => row.status === "en_production", confirm: { title: "Envoyer en contrôle", description: "Envoyer en contrôle qualité ?", confirmText: "Envoyer" } },
// production.tsx losses : perm production.losses → production.complete
{ action: "losses", label: "Déclarer pertes", kind: "default", perm: "production.complete", visible: (row) => row.status === "preparation" || row.status === "en_production", confirm: { title: "Déclarer les pertes", description: "Saisir les pertes ?", confirmText: "Saisir" } },
// production.tsx release : perm production.release → production.validate
{ action: "release", label: "Libérer", kind: "default", perm: "production.validate", visible: (row) => row.status === "termine", confirm: { title: "Libérer", description: "Libérer l'ordre ?", confirmText: "Libérer" } },
```

- [ ] **Step 4: Typecheck + commit**

Run: `cd frontend && npm run typecheck`
Expected: PASS.

```bash
git add frontend/services/crud/configs/sales.tsx frontend/services/crud/configs/purchasing.tsx frontend/services/crud/configs/quality.tsx frontend/services/crud/configs/settings.tsx frontend/services/crud/configs/production.tsx
git commit -m "fix(rbac): aligne perms frontend sur require_permission backend"
```

---

### Task 5: Fantômes + role.delete backend

**Files:**
- Modify: `backend/app/permissions/permissions.py` (ajout `role.delete`)
- Modify: `frontend/lib/rbac.ts` (union + liste ADMINISTRATEUR)
- Modify: `frontend/services/crud/configs/accounting.tsx` (retirer `archive: "accounting.delete"` ×4 → champ `archive` supprimé du littéral `perms`, `archiveable: false` déjà présent)
- Modify: `frontend/services/crud/configs/production.tsx` (`workCentersConfig`: retirer `archive`, ajouter `archiveable: false`)
- Modify: `frontend/services/crud/configs/recipes.tsx` (`recipesConfig`: ajouter `archiveable: false`)

**Interfaces:**
- Consumes: Task 4 (configs propres).
- Produces: `role.delete` détenable par ADMINISTRATEUR ; zéro référence aux 5 fantômes ; Task 9 vérifie la matrice.

- [ ] **Step 1: Écrire le test backend d'abord (TDD)**

```python
# backend/tests/test_role_delete_permission.py
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS


def test_role_delete_is_defined():
    assert "role.delete" in PERMISSION_DEFINITIONS


def test_administrateur_has_role_delete():
    assert "role.delete" in ROLE_DEFAULT_PERMISSIONS["ADMINISTRATEUR"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_role_delete_permission.py -v`
Expected: FAIL (`role.delete` absent).

- [ ] **Step 3: Backend — ajouter la définition**

Dans `backend/app/permissions/permissions.py`, après `"role.update": "Modifier un rôle",` :

```python
"role.delete": "Supprimer un rôle",
```

`ADMINISTRATEUR_PERMISSIONS` = tout sauf ségrégation → `role.delete` inclus automatiquement (non listé dans l'exclusion). Vérifier que `ROLE_DEFAULT_PERMISSIONS["ADMINISTRATEUR"]` pointe bien sur `ADMINISTRATEUR_PERMISSIONS` (oui, ligne 177).

- [ ] **Step 4: Vérifier si la table Permission en DB doit être seedée**

Run: `rg "seed.*permission|PERMISSION_DEFINITIONS" backend/app --glob '*.py' -l`
Si un seed synchronise `Permission` depuis `PERMISSION_DEFINITIONS`, le test d'intégration Task 9 le couvrira ; sinon documenter dans le message de commit qu'une resync manuelle (`flask seed` ou équivalent) est requise si les permissions sont persistées.

- [ ] **Step 5: Frontend rbac.ts — union + ADMINISTRATEUR**

```ts
| "role.read" | "role.create" | "role.update" | "role.delete"
```

Et dans la liste `ADMINISTRATEUR`, après `"role.read", "role.create", "role.update",` ajouter `"role.delete",`.

- [ ] **Step 6: Configs — retirer les archives fantômes**

`accounting.tsx` (×4 : accounts, fiscalYears, accountingPeriods, journalEntries) : supprimer la ligne `archive: "accounting.delete",` du littéral `perms` (garder read/create/update ; `archiveable: false` déjà présent sauf journalEntries — ajouter `archiveable: false` à `journalEntriesConfig`).

`production.tsx` `workCentersConfig` : supprimer `archive: "production.delete",`, ajouter `archiveable: false,`.

`recipes.tsx` `recipesConfig` : ajouter `archiveable: false,` (aucune route DELETE recette backend).

- [ ] **Step 7: Run tests + typecheck**

Run: `cd backend && pytest tests/test_role_delete_permission.py -v`
Expected: PASS.
Run: `cd frontend && npm run typecheck`
Expected: PASS.
Run: `rg "accounting\.delete|production\.delete|user\.roles|recipe\.delete" frontend/services/crud/configs/ || echo CLEAN`
Expected: `CLEAN`.

- [ ] **Step 8: Commit**

```bash
git add backend/app/permissions/permissions.py backend/tests/test_role_delete_permission.py frontend/lib/rbac.ts frontend/services/crud/configs/accounting.tsx frontend/services/crud/configs/production.tsx frontend/services/crud/configs/recipes.tsx
git commit -m "fix(rbac): role.delete defini + purge perms fantomes"
```

---

### Task 6: qualityControlsConfig non éditable/non archivable

**Files:**
- Modify: `frontend/services/crud/configs/quality.tsx:109-133`

**Interfaces:**
- Consumes: Task 4.
- Produces: page Contrôles sans boutons Modifier/Archiver morts (backend sans `PUT /controls/<id>` ni DELETE).

- [ ] **Step 1: Appliquer**

Dans `qualityControlsConfig`, après `actionsPlacement: "table",` ajouter :

```tsx
archiveable: false,
editable: false,
```

- [ ] **Step 2: Typecheck + commit**

Run: `cd frontend && npm run typecheck`
Expected: PASS.

```bash
git add frontend/services/crud/configs/quality.tsx
git commit -m "fix(quality): controles non editables ni archivables (pas de route backend)"
```

---

### Task 7: Cookie miroir + ForbiddenState + logout (B)

**Files:**
- Modify: `frontend/lib/auth-session.ts` (miroir cookie `token` 1 an, `SameSite=Lax`)
- Modify: `frontend/store/authStore.ts:59,82-85` (écrire/effacer le cookie au login/logout)
- Create: `frontend/components/shared/ForbiddenState.tsx`
- Modify: `frontend/components/providers/AuthProvider.tsx` (écoute `gestboulan:unauthorized` → toast + redirect login)

**Interfaces:**
- Consumes: `forceLogout` Task 1, `extractRequiredPermission` Task 2.
- Produces: `middleware.ts` (inchangé, lit déjà le cookie `token`) devient effectif ; `ForbiddenState` réutilisable par les futures pages 403.

- [ ] **Step 1: auth-session.ts — miroir cookie**

```ts
const setCookie = (value: string | null): void => {
  if (typeof document === "undefined") return;
  if (value === null) {
    document.cookie = "token=; Path=/; Max-Age=0; SameSite=Lax";
  } else {
    document.cookie = `token=${value}; Path=/; Max-Age=31536000; SameSite=Lax`;
  }
};
```

Appeler `setCookie(access)` dans `setTokens`, `setCookie(null)` dans `clearTokens`.

- [ ] **Step 2: ForbiddenState**

```tsx
"use client";

import { Button } from "@/components/ui/button";

export function ForbiddenState({ permission }: { permission?: string | null }) {
  return (
    <div role="alert" className="mx-auto max-w-md rounded-lg border p-6 text-center">
      <h2 className="text-lg font-semibold">Accès refusé</h2>
      <p className="mt-2 text-sm text-muted-foreground">
        {permission
          ? `Permission manquante : ${permission}. Contactez votre administrateur.`
          : "Vous n'avez pas la permission d'accéder à cette ressource."}
      </p>
      <Button className="mt-4" onClick={() => (window.location.href = "/dashboard")}>
        Retour au tableau de bord
      </Button>
    </div>
  );
}
```

- [ ] **Step 3: AuthProvider — handler unauthorized**

```tsx
"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/store/authStore";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const checkAuth = useAuth((s) => s.checkAuth);
  const router = useRouter();

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  useEffect(() => {
    const onUnauthorized = () => router.replace("/auth/login?reason=session_expired");
    window.addEventListener("gestboulan:unauthorized", onUnauthorized);
    return () => window.removeEventListener("gestboulan:unauthorized", onUnauthorized);
  }, [router]);

  return <>{children}</>;
}
```

- [ ] **Step 4: Typecheck + commit**

Run: `cd frontend && npm run typecheck`
Expected: PASS.

```bash
git add frontend/lib/auth-session.ts frontend/components/shared/ForbiddenState.tsx frontend/components/providers/AuthProvider.tsx
git commit -m "feat(auth): cookie miroir + etat 403 + redirect session expiree"
```

---

### Task 8: Matrice RBAC create + suites vertes

**Files:**
- Create: `backend/tests/test_rbac_create_matrix.py`
- Modify: aucun (correctif si rouge : retourner à la tâche fautive, 1 fix à la fois)

**Interfaces:**
- Consumes: toutes les tâches 1-7.
- Produces: garde-fou permanent ; suites backend + frontend vertes.

Note (spec §4-B item 11) : audit effectué — tous les `GET /accounting/*` portent déjà `@require_permission("accounting.read")` (`accounting.py:27,34,49,64,84,99,105,119,133...`). Aucun changement requis ; la matrice Task 8 couvre les POST.

- [ ] **Step 1: Write the matrix test**

```python
# backend/tests/test_rbac_create_matrix.py
"""Chaque POST create x chaque role : 201 si perm, 403 sinon, jamais 401 (token valide)."""
import pytest

CASES = [
    ("/suppliers", "supplier.create", {"reference": "F001", "label": "Fournisseur Test"}),
    ("/sales/customers", "customer.create", {"reference": "C001", "label": "Client Test"}),
    ("/recipes", "recipe.create", {
        "code": "R001", "label": "Recette Test", "product_id": 1,
        "quantity": 1, "yield": 1, "status": "draft", "ingredients": [],
    }),
    ("/billing/invoices", "invoice.create", {
        "invoice_type": "client", "customer_id": 1,
        "issue_date": "2026-09-15", "items": [],
    }),
    ("/accounting/accounts", "accounting.create", {
        "code": "601000", "name": "Achats", "account_type": "CHARGES",
    }),
]

# Rempli depuis ROLE_DEFAULT_PERMISSIONS : role -> set(perms)
from app.permissions.permissions import ROLE_DEFAULT_PERMISSIONS


@pytest.mark.parametrize("path,perm,payload", CASES)
@pytest.mark.parametrize("role", sorted(ROLE_DEFAULT_PERMISSIONS))
def test_create_matrix(client, auth_headers, path, perm, payload, role):
    headers = auth_headers(role)
    res = client.post(f"/api/v1{path}", json=payload, headers=headers)
    assert res.status_code != 401, f"{role} {path}: 401 avec token valide"
    if perm in ROLE_DEFAULT_PERMISSIONS[role]:
        assert res.status_code in (201, 400, 422), f"{role} {path}: {res.status_code}"
    else:
        assert res.status_code == 403, f"{role} {path}: attendu 403, recu {res.status_code}"
```

Adapter `client` / `auth_headers` aux fixtures existantes du repo (`tests/conftest.py` — vérifier les noms avant d'exécuter ; si différents, renommer dans le test, pas dans le conftest).

- [ ] **Step 2: Run backend tests**

Run: `cd backend && pytest tests/test_rbac_create_matrix.py tests/test_role_delete_permission.py -v`
Expected: PASS (ou 400/422 acceptés côté payload, jamais 401/403 inattendus).

- [ ] **Step 3: Run suites complètes**

Run: `cd backend && pytest tests/ -x -q`
Expected: PASS.
Run: `cd frontend && npm run typecheck && npm test`
Expected: PASS.

- [ ] **Step 4: Vérification manuelle 16-min**

Login → Enregistrer recette OK → forcer expiration access token (ou attendre 16 min) → Enregistrer → refresh silencieux, 201. Refresh révoqué → redirection `/auth/login?reason=session_expired`.

- [ ] **Step 5: Commit**

```bash
git add backend/tests/test_rbac_create_matrix.py
git commit -m "test(rbac): matrice POST create x roles"
```

---

### Task 9: Code mort §11.1 AGENTS.md

**Files:**
- Modify: `backend/models/production.py` (retirer `_ORDER_TRANSITIONS` non utilisé)
- Modify: `backend/models/base.py` ou `backend/models/reference.py` (supprimer un des deux `SoftDeleteMixin` doublons, garder l'import unique)

**Interfaces:**
- Consumes: Task 8 (suites vertes avant nettoyage).
- Produces: code mort supprimé, suites toujours vertes.

- [ ] **Step 1: Localiser**

Run: `rg "_ORDER_TRANSITIONS" backend/ && rg "class SoftDeleteMixin" backend/`
Expected: 1 définition + 0 usages pour `_ORDER_TRANSITIONS` ; 2 définitions `SoftDeleteMixin`.

- [ ] **Step 2: Supprimer (2 edits chirurgicaux, rien d'autre)**

- [ ] **Step 3: Run backend tests**

Run: `cd backend && pytest tests/ -x -q`
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add backend/models/production.py backend/models/base.py backend/models/reference.py
git commit -m "chore: supprime code mort (_ORDER_TRANSITIONS, SoftDeleteMixin doublon)"
```
