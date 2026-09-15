# Design — Fix 401 boutons Enregistrer + matrice RBAC (A+B)

Date : 2026-09-15
Statut : validé par utilisateur (A+B)
Périmètre : un seul cycle spec → plan → implémentation. Pas de refonte UX large (hors scope C).

## 1. Problème

- Tous les `Enregistrer` passent par `ResourceCrudPage.handleSubmit` → RTK `createMutation` (`frontend/components/shared/ResourceCrudPage.tsx:126-151`).
- RTK `frontend/services/store.ts:10-19` pose le header Bearer mais ne gère ni le refresh ni le retry 401, contrairement à `frontend/lib/http.ts:119-143` (`apiFetch`).
- JWT access 15 min : après expiration, chaque POST RTK répond 401, affiché brut par `frontend/lib/error.ts:49-51` (`Erreur 401`).
- Confusions 401/403/404 dues à 4 mismatches perm frontend/backend + 5 permissions fantômes + select Lot `/batches` inexistant.

## 2. Objectifs / succès

- Enregistrer fonctionne token frais ET token expiré (refresh auto 1x, sinon toast session expirée + redirection login).
- Distinction UI 401 (session) vs 403 (permission manquante + nom de perm) vs 404 (route absente).
- Zéro permission fantôme dans `frontend/services/crud/configs/*.tsx`.
- Chaque `workflowActions.perm` / `childCreateActions.perm` == `@require_permission` backend correspondant.
- `ReferenceSelect` lot qualité fonctionnel (`/stock/batches`).
- Tests : matrice RBAC create par rôle + test refresh RTK. Coverage cible 80%.

## 3. Architecture

- `services/store.ts` : `baseQueryWithReauth` enveloppant `fetchBaseQuery` — intercepte 401, appelle `POST /api/auth/refresh` (déjà `refreshAccessToken`), rejoue la requête 1x, sinon `forceLogout()` + event `gestboulan:unauthorized`.
- `AuthProvider` / `ReduxProvider` : écoute l'event, toast + `router.replace("/auth/login?reason=session_expired")`.
- `lib/error.ts` : `extractApiError` enrichi — `401 → "Session expirée, reconnectez-vous"`, `403 → "Permission manquante : {code}"` (extrait `data.error.code` / message backend `Permission requise : x`), 404 → `Ressource introuvable`.
- Cookie httpOnly (B) : `authStore.login`/`setTokens` miroite `access_token` en cookie `token` (lecture `middleware.ts` existant) ; logout le supprime. Sans casser `localStorage` (double écriture transitoire).
- RBAC : backend `permissions.py` reste source de vérité. Frontend `rbac.ts` union déjà sync (123/123) — ne plus utiliser `hasPermission()` statique pour le gating ; `use-permission.ts` + `use-route-guard.ts` (perms `/auth/me`) font foi. `hasPermission` marqué deprecated ou régénéré.

## 4. Composants / changements

### A — Minimal (recommandé d'abord)
1. `frontend/services/store.ts` : `baseQueryWithReauth` + retry 1x + file d'attente anti-race (comme `http.ts:isRefreshing`).
2. `frontend/lib/error.ts` : messages 401/403/404 explicites + exposition `requiredPermission`.
3. `frontend/components/shared/ReferenceSelect.tsx:29` : `batches: "/batches"` → `"/stock/batches"`.
4. Renommages perms (frontend aligné backend) :
   - `sales.tsx:185` `sales.ready` (bouton Prête) → `sales.prepare` (backend `sales.py:136`).
   - `purchasing.tsx:183` `purchase.send` → `purchase.validate` (backend `purchasing.py:125`).
   - `purchasing.tsx:141,184` `purchase.cancel` → `purchase.update` (backend `purchasing.py:131`) OU changer backend vers `purchase.cancel` — décision : aligner frontend sur backend (`purchase.update`), documenter.
   - `sales.tsx:90` `customer.reactivate` (workflow) → backend `sales.py:70` exige `customer.update` : garder `customer.reactivate` comme confort mais l'action doit checker `customer.update` ; décision : perm `customer.update`.
   - `quality.tsx:179` child `results` perm `quality.update` → `quality.control.create` (backend `quality.py:98`).
   - `settings.tsx:78` child `roles` perm `user.roles` → `user.update` (backend `users.py:56`).
5. Fantômes (vérifié : aucune de ces perms n'est dans `PERMISSION_DEFINITIONS`) :
   - `accounting.delete` → retirer le champ `archive` (`archiveable:false` déjà sur les 4 configs).
   - `production.delete` (`workCentersConfig`) → `archiveable:false` (pas de `DELETE /production/work-centers` backend).
   - `role.delete` (`rolesConfig`) : cas particulier — la route `DELETE /roles/<id>` existe (`roles.py:66`) mais exige `role.delete`, absent des définitions et de tous les rôles → 403 garanti. Décision : ajouter `role.delete` à `PERMISSION_DEFINITIONS` + grant ADMINISTRATEUR uniquement, + union `Permission` frontend et liste ADMINISTRATEUR.
   - `recipe.delete` (`recipesConfig`) : aucune route DELETE recette backend (`recipes.py` : list/create/get/update/publish/versions/requirements/availability uniquement) → `archiveable:false` sur `recipesConfig`.
   - `user.roles` → voir (4).
6. `types.ts:107,119` doublon `"customers"` / `"sales/customers"` → garder `"sales/customers"`, migrer `salesOrdersConfig` ligne 167.

### B — Standard (même cycle, après A)
7. Cookie `token` miroir httpOnly + suppression au logout ; `middleware.ts` inchangé (lit déjà le cookie).
8. Page/composant `ForbiddenState` (403 avec perm requise + bouton retour dashboard).
9. `qualityControlsConfig` : `editable:false` (pas de `PUT /controls/<id>` backend) OU ajouter `PUT /quality/controls/<id>` backend — décision : `editable:false` + `archiveable:false` (entité workflow).
10. `recipesConfig` child `versions` : vérifié OK — `POST /recipes/<id>/versions` existe (`recipes.py:74`, perm `recipe.version` match). Aucun changement.
11. Audit `GET accounting/*` sans `@require_permission` (`accounting.py:28,35,48...`) : ajouter `accounting.read` partout.
12. Nettoyage §11.1 AGENTS.md : `_ORDER_TRANSITIONS`, `SoftDeleteMixin` doublons (suppression pure, sans comportement).
13. Tests : `backend/tests/test_rbac_create_matrix.py` (chaque POST create × chaque rôle : 201 ou 403, jamais 401 token valide) ; Vitest `store.reauth.test` (401 → refresh → retry OK ; refresh KO → logout) ; `ReferenceSelect batches` test.

## 5. Data flow

- Enregistrer : Dialog → `handleSubmit` → RTK `POST /api/{resource}` (rewrite → `/api/v1/{resource}`) → `baseQueryWithReauth` injecte Bearer → 401 ? refresh → retry → 201/403/422 → toast ciblé → invalidation tag LIST.
- Selects : `ReferenceSelect` via `apiFetch` (refresh déjà OK) → `/stock/batches?limit=100` avec `stock.read`.

## 6. Erreurs

- 401 : retry auto 1x ; échec → clearTokens + event + toast session expirée.
- 403 : message `Permission manquante : <code>` + masquage bouton (déjà `canCreate/canUpdate` via perms `/auth/me`).
- 409 : inchangé (`isConflictError`).
- 422/400 : message métier backend affiché tel quel.

## 7. Non-objectifs

- Pas de refonte visuelle formulaires, pas d'exports cross-page, pas de worker Celery, pas de changement workflow métier (statuts OF/ventes/qualité inchangés).

## 8. Vérification

- `pytest backend/tests/test_rbac_create_matrix.py -v`
- `cd frontend && npm run typecheck && npm test`
- Manuel : login → Enregistrer OK ; attendre 16 min (ou forcer `exp`) → Enregistrer → refresh silencieux OK ; refresh révoqué → redirection login ; DIRECTEUR bouton Prête visible uniquement si `sales.prepare` ; contrôle qualité : select Lot charge `/stock/batches`.

## 9. Risques

- Race refresh parallèle RTK : file d'attente partagée avec `http.ts` ou mutex local.
- `purchase.cancel` vs `purchase.update` : changement visible des boutons Annuler pour MAGASINIER/COMMERCIAL — valider métier avant.
- Cookie httpOnly nécessite adaptation backend login/logout (Set-Cookie) + `credentials:include` — si trop invasif, fallback : cookie JS lisible court-terme (documenté comme transitoire).
