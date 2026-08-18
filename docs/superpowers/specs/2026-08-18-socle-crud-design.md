# Design — Socle CRUD réutilisable + Référentiel

**Date** : 2026-08-18
**Source** : `Guide_CRUD_Workflows_ERP_Boulangerie.docx`

## 1. Objectif

Implémenter le guide CRUD de l'ERP : construire un socle CRUD réutilisable
conforme aux normes ERP (archivage logique, RBAC, audit, versioning,
formatage métier, extensibilité workflow), puis l'appliquer au référentiel
(produits, matières premières, fournisseurs, clients, catégories, unités).

L'état actuel du frontend est constitué uniquement de listes en lecture
seule. Ce socle est la Phase 0 ; le référentiel est la Phase 1. Les phases
suivantes (achats, production, stock, qualité, ventes, facturation,
comptabilité, admin, rapports) réutiliseront les mêmes patterns.

## 2. Décisions validées

| Sujet | Décision |
|---|---|
| Couche données | **RTK Query** (`@reduxjs/toolkit`, `react-redux`) |
| Pattern formulaire | **Modales** (`FormDialog`) pour créer/éditer |
| Direction visuelle | **Fournil chaleureux** (fond crème chaud, teal, ambre/blé, Fraunces) |
| Suppression | **Archivage intelligent** : jamais de suppression dure dans le socle ; soft-delete + réactivation |
| Périmètre Phase 0 | Socle complet : DataTable+actions, filtres, tri, pagination, FormDialog, ConfirmDialog, détail+audit, export CSV, RBAC |
| Architecture | **Orchestrateur configurable** `ResourceCrudPage<T>` + `createCrudApi()` |
| Périmètre Phase 1 | Produits, Matières premières, Fournisseurs, Clients, Catégories (produit/matière), Unités |

## 3. Lacunes ERP corrigées

1. **Audit** : exposer l'historique des opérations par entité (qui, quoi, quand, diff old/new) dans la vue détail.
2. **Concurrence (optimistic locking)** : colonne `version` ; un PUT avec version périmée renvoie 409 → rechargement.
3. **Formatage métier** : colonnes typées (currency, number, date, status) via `lib/format.ts`.
4. **Échappatoire workflow** : `extraActions` dans la config pour les transitions d'état (catégories B/C).
5. **Sélecteurs référentiels** : `ReferenceSelect` n'expose que les entités actives (+ archivées en édition).

## 4. Architecture technique

### 4.1 Couche données (RTK Query)

- Dépendances : `@reduxjs/toolkit`, `react-redux`.
- `services/store.ts` : `configureStore` avec `apiSlice` (`createApi` +
  `fetchBaseQuery` base `/api`), injection du token JWT, gestion du refresh 401
  (réutilise `lib/auth-session.ts`).
- `ReduxProvider` monté dans `app/layout.tsx` (sous `AuthProvider`).
- L'auth Zustand existante est conservée telle quelle.

### 4.2 `createCrudApi` (services/crud/crudApi.ts)

```ts
createCrudApi<T, TCreate, TUpdate>(config: {
  tag: string;                    // tag d'invalidation
  baseUrl: string;                // ex. "products"
})
```

Génère les endpoints RTK Query :
- `list` — GET `{baseUrl}?page=&limit=&search=&is_active=`
- `get` — GET `{baseUrl}/{id}`
- `create` — POST
- `update` — PUT `{baseUrl}/{id}` (body : champs + `version`)
- `archive` — DELETE `{baseUrl}/{id}` (soft-delete)
- `reactivate` — POST `{baseUrl}/{id}/reactivate`

Invalidation automatique : toute mutation invalide
`[{type: tag, id: "LIST"}]`.

### 4.3 `ResourceCrudPage` (components/shared/ResourceCrudPage.tsx)

Composant orchestrateur configurable. Rendu : `PageHeader` + `FilterBar` +
`DataTable` (avec actions Modifier/Archiver/Réactiver) + `FormDialog` +
`ConfirmDialog` + `ExportButton` + `DetailPanel`.

Config (par module, ~50 lignes) :

```ts
interface CrudResourceConfig<T, TCreate, TUpdate> {
  title: string;
  description?: string;
  resource: string;                // baseUrl
  columns: CrudColumn<T>[];        // key, header, type, sortable, accessor
  schema: CrudFormSchema;          // Zod create/edit
  labels: { create: string; edit: string; archive: string; reactivate: string };
  perms: { read: string; create: string; update: string; archive: string };
  searchKeys?: string[];
  extraActions?: CrudAction<T>[];  // transitions workflow (cat. B/C)
  detailPanel?: (row: T) => ReactNode;
  rowClick?: "detail" | undefined;
}
```

### 4.4 Types (services/crud/types.ts)

- `CrudColumn<T>` : `{ key, header, type?: "text"|"currency"|"number"|"date"|"status", sortable?, accessor?, className? }`
- `CrudAction<T>` : `{ label, perm?, kind?: "default"|"destructive", onClick(row) }`
- `CrudFormProps<T, TCreate, TUpdate>` : champs RHF

## 5. Composants

| Composant | Rôle |
|---|---|
| `DataTable` (enrichi) | colonnes typées (currency/number/date/status), tri, pagination, actions de ligne |
| `FilterBar` (branché) | recherche + bouton réinitialiser |
| `ConfirmDialog` (branché) | confirmation archive/réactivation/actions sensibles |
| `StatusBadge` (enrichi) | états métier (actif/archivé + statuts workflows) |
| `FormDialog` (nouveau) | modale RHF+Zod create/edit ; 409 → message + rechargement |
| `DetailPanel` (nouveau) | fiche + onglet « Historique » (audit) |
| `ReferenceSelect` (nouveau) | entités actives (+ archivées en édition) |
| `ExportButton` (nouveau) | export CSV (page ou résultat filtré) |
| `PageHeader` (existant) | conservé |
| RBAC | boutons masqués selon `perms` (vérification réelle côté backend) |

## 6. Identité visuelle « fournil chaleureux »

- Tokens : fond très légèrement crème chaud (ajustement `--background`), teal
  profond `#0E8C8C` conservé, ambre/blé `#D97706` pour les accents de statut.
- Fraunces affirmée pour les titres de page et de modale ; typographie
  tabulaire pour les montants.
- Signature : bandeau de module (icône + code du référentiel + trait d'accent
  chaud) dans `PageHeader` / `ResourceCrudPage`.

## 7. Backend requis

### 7.1 Versioning

- `models/base.py` : ajouter `VersionMixin` (`version` Integer, défaut 1,
  incrémentée à chaque update).
- Appliquer aux entités du référentiel (produits, matières, catégories,
  unités) — `SoftDeleteMixin` existant conservé. Étendu aux modules workflow
  dans leurs phases respectives.

### 7.2 Audit

- `models/audit.py` : `AuditLog.to_dict()` — id, action, module, entity,
  entity_id, old_values, new_values, timestamp, username, ip_address.
- `routes/audit.py` : `GET /api/v1/audit?module=&entity=&entity_id=` filtré
  par permission `audit.read`, trié par timestamp desc.
- Enregistrer le blueprint dans `routes/__init__.py`.

### 7.3 Conflit de version

- `errors/exceptions.py` : `ConflictError` (409) si absent.
- `reference_service.update_reference` : si `version` fournie dans le body,
  la comparer à `obj.version` ; divergence → `ConflictError` (409).

### 7.4 Permission audit

- Ajouter `audit.read` à `PERMISSION_DEFINITIONS` et aux rôles admin.

## 8. Tests

- **Frontend** (Vitest + RTL + MSW) : `ResourceCrudPage` (rendu, actions,
  invalidation), `FormDialog` (soumission, erreur 409), `ExportButton` (CSV).
- **Backend** (pytest) : endpoint audit, conflit de version (409),
  soft-delete/réactivation existants.

## 9. Vérification

- Backend : `python -m pytest` (backend).
- Frontend : `npm run lint` + `npm test`.
- Parcours manuel : créer → modifier → archiver → réactiver un produit ;
  conflit 409 simulé ; export CSV.