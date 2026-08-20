# Design — Modales CRUD sur tous les modules

**Date** : 2026-08-20
**Source** : Guide_CRUD_Workflows_ERP_Boulangerie.docx + socle CRUD existant (2026-08-18-socle-crud-design.md)

## 1. Objectif

Étendre le socle CRUD (déjà appliqué au module Référentiels) à l'ensemble des
9 modules restants de l'ERP : Achats, Ventes, Stock, Production, Recettes,
Qualité, Facturation, Comptabilité, Paramètres. Chaque écran obtient une
modale de création/édition (« Ajouter … »), un bouton en haut à droite au-dessus
du tableau, la pagination conservée, et les transitions de workflow via actions
de ligne, conformes au guide CRUD (archivage logique, RBAC, audit, versioning).

## 2. Décisions validées

| Sujet | Décision |
|---|---|
| Approche | **C — Extension du socle** : `ResourceCrudPage` pour entités simples + nouveau `DocumentFormDialog` pour documents à lignes |
| Pattern formulaire | Modales réutilisables (`FormDialog` / `DocumentFormDialog`) |
| Placement bouton | « Ajouter … » en haut à droite, au-dessus du tableau (avec pagination) |
| Entités simples | Passent par `ResourceCrudPage` existant (config seule) |
| Documents à lignes | Passent par `config.document` → `DocumentFormDialog` (en-tête + grille de lignes + totaux) |
| Workflows | Transitions d'état via `extraActions` + `ConfirmDialog` ; actions backend génériques via `createCrudApi.action(id, nomAction)` |
| Couche données | RTK Query existant (`createCrudApi`) ; toute mutation invalide `{type: tag, id: "LIST"}` |
| Erreurs | Inline dans la modale ; 409 conflit version → message + rechargement ; erreurs workflow → message avec `error.code` |
| Séquençage | 3 vagues (simple → documents → facturation/comptabilité), chaque vague = TDD + commit |

## 3. Cartographie des modules

### 3.1 Achats (`/purchases`)

| Entité | Type | Actions workflow |
|---|---|---|
| Fournisseurs | Simple | — |
| Commandes fournisseurs | Document (lignes : matière, qté, prix) | Envoyer, Annuler |

Backend : `purchasing.py` — GET/POST/PUT/DELETE/reactivate suppliers ; GET/POST/PUT + send/cancel purchase-orders.

### 3.2 Ventes (`/sales`)

| Entité | Type | Actions workflow |
|---|---|---|
| Clients | Simple | — |
| Commandes clients | Document (lignes : produit, qté, prix, remise) | — |

Backend : `sales.py` — GET/POST/PUT/reactivate customers ; GET/POST/GET/PUT orders ; GET/POST deliveries.

### 3.3 Stock (`/stock`)

| Entité | Type | Actions workflow |
|---|---|---|
| Emplacements | Simple | — |
| Ajustements | Simple | Valider, Annuler |
| Inventaires | Simple | Compléter, Valider |

Backend : `stock.py` — GET/POST locations ; GET/POST batches ; GET/POST adjustments + validate/cancel ; GET/POST inventories + complete/validate.

### 3.4 Production (`/production`)

| Entité | Type | Actions workflow |
|---|---|---|
| Postes de travail | Simple | — |
| Ordres de fabrication | Document (recette figée + qté) | Planifier, Valider, Préparer, Démarrer, Consommer, Produire, Qualité, Terminer, Annuler, Libérer |

Backend : `production.py` — GET/POST/PUT orders + plan/validate/prepare/start/consume/produce/to-quality/complete/cancel/release ; GET/POST/PUT work-centers.

### 3.5 Recettes (`/recipes`)

| Entité | Type | Actions workflow |
|---|---|---|
| Recettes | Document (en-tête + ingrédients + rendement) | Publier, Nouvelle version |

Backend : `recipes.py` — GET/POST/PUT + publish/versions/requirements/availability.

### 3.6 Qualité (`/quality`)

| Entité | Type | Actions workflow |
|---|---|---|
| Critères | Simple | — |
| Contrôles qualité | Document (résultats par critère) | Saisir résultats, Finaliser |

Backend : `quality.py` — GET/POST/PUT criteria ; GET/POST controls + results/finalize/status.

### 3.7 Facturation (`/billing`)

| Entité | Type | Actions workflow |
|---|---|---|
| Moyens de paiement | Simple | — |
| Factures | Document (lignes) | Émettre, Annuler, Enregistrer paiement |
| Avoirs | Document (lignes) | — |
| Paiements | Simple | — |

Backend : `billing.py` — GET/POST/PUT invoices + issue/cancel/pay ; GET/POST credit-notes ; GET payments ; GET/POST methods.

### 3.8 Comptabilité (`/accounting`)

| Entité | Type | Actions workflow |
|---|---|---|
| Comptes | Simple | — |
| Exercices / Périodes | Simple | — |
| Écritures journal | Document (lignes débit/crédit) | Contre-passer |

Backend : `accounting.py` — GET accounts/fiscal-years/periods ; GET/POST journal-entries + reverse.

### 3.9 Paramètres (`/settings`)

| Entité | Type | Actions workflow |
|---|---|---|
| Utilisateurs | Simple | Activer/Désactiver |
| Rôles | Simple | — |

Backend : `users.py` — GET/POST/PUT + roles/activate/deactivate ; `roles.py` — GET.

## 4. Composants

### 4.1 `DocumentFormDialog` (nouveau, `components/shared/`)

Modale de document : en-tête (champs `FormDialog`) + grille de lignes dynamiques
+ totaux calculés. Réutilise le style et le comportement de `FormDialog`.

```ts
interface DocumentConfig<T, TLine> {
  lineLabel: string;                       // ex. "Ligne"
  lineFields: CrudFormField[];             // colonnes de la grille
  getLines: (values) => TLine[];           // lecture lignes depuis values
  setLines: (values, lines) => void;       // écriture lignes dans values
  computeTotals?: (lines: TLine[]) => { label: string; value: number }[];
}
```

### 4.2 `ResourceCrudPage` (modifié)

- Détecte `config.document` → rend `DocumentFormDialog` au lieu de `FormDialog`.
- Ajoute `actionsPlacement?: "header" | "table"` → bouton « Ajouter … » en haut
  à droite au-dessus du tableau (par défaut `"table"` pour les nouveaux modules ;
  `"header"` conservé pour Référentiels).
- Passe la pagination existante à `DataTable` (inchangée).

### 4.3 `FormDialog` (modifié)

- Accepte le champ `kind: "lines"` (délègue à la grille partagée).
- Élargit `reference.source` à toutes les sources référentielles et entités
  (customers, suppliers, products, raw-materials, work-centers,
  payment-methods, recipes, units, catégories…).

### 4.4 `createCrudApi` (étendu)

- Ajoute `action(id, actionName, body?)` → `POST {baseUrl}/{id}/{actionName}`
  (workflows) avec invalidation `LIST` + tag de l'entité.
- Ajoute `createChild(parentId, childPath, body)` → `POST {baseUrl}/{id}/{childPath}`
  (ex. versions de recette, résultats de contrôle, paiements de facture).

### 4.5 Configs (`services/crud/configs/`)

Un fichier par module :

- `purchasing.ts` : suppliersConfig, purchaseOrdersConfig
- `sales.ts` : customersConfig, salesOrdersConfig
- `stock.ts` : stockLocationsConfig, stockAdjustmentsConfig, inventoriesConfig
- `production.ts` : workCentersConfig, productionOrdersConfig
- `recipes.ts` : recipesConfig
- `quality.ts` : qualityCriteriaConfig, qualityControlsConfig
- `billing.ts` : paymentMethodsConfig, invoicesConfig, creditNotesConfig, paymentsConfig
- `accounting.ts` : accountsConfig, fiscalYearsConfig, accountingPeriodsConfig, journalEntriesConfig
- `settings.ts` : usersConfig, rolesConfig

Chaque config suit `CrudResourceConfig<T>` (columns, labels, perms, schema,
extraActions, document si besoin).

## 5. Data flow

1. Page module → `ResourceCrudPage` avec une config.
2. `createCrudApi` (RTK Query) fournit list/get/create/update/archive/reactivate/action.
3. Modale (FormDialog / DocumentFormDialog) → mutation → invalidation `LIST` →
   refetch automatique → pagination conservée.
4. `DetailPanel` (déjà en place) expose la fiche + historique d'audit.

## 6. Erreurs

- Erreurs de validation / mutation → inline dans la modale.
- 409 conflit version → `isConflictError` → message + rechargement (pattern existant).
- Erreurs workflow (statut invalide) → message avec `error.code` backend.

## 7. Tests (Vitest + RTL)

- `DocumentFormDialog` : ajout/suppression de lignes, calcul des totaux,
  soumission, champ `kind: "lines"`.
- `ResourceCrudPage` : rendu du bouton « Ajouter … » en haut à droite,
  ouverture de la modale document, pagination conservée.
- Configs : un test par config — cohérence colonnes/champs/perms.
- `createCrudApi` : `action` appelle le bon endpoint POST et invalide `LIST`.

## 8. Vérification

- `npx vitest run` → tout passe (nouveaux tests + régression existante).
- `npx tsc --noEmit` → clean.
- `npm run lint` → clean.
- Parcours manuel : créer/modifier/archiver/réactiver une entité simple ;
  créer un document à lignes (ex. commande fournisseur) ; déclencher une
  transition workflow ; vérifier pagination + bouton en haut à droite.

## 9. Hors périmètre

- Écrans de rapport/dashboard avancés (déjà partiellement présents).
- Validation Zod complète (thread dédié) — validation inline minimale conservée.
- Toast global (thread dédié) — erreurs inline.
- Export PDF des documents (thread dédié).