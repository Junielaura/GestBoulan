# Spec — Jalon 2 : Référentiels (Unités, Produits, Matières) — API backend

**Date :** 2026-08-11
**Jalon :** 2 (après jalon 1 : socle + auth + RBAC)
**Référentiel :** spec ERP `2026-08-11-gestboulan-erp-design.md` (sections 2.1, 4.2, 6)
**Portée :** backend uniquement. Frontend : jalon dédié ultérieur.
**Décisions utilisateur :** fournisseurs hors périmètre (réservés au jalon Achats) ; attributs essentiels (pas de table Emballage séparée) ; backend seul.

## 1. Objectif

Fournir l'API CRUD des référentiels de base du système, entièrement sécurisée par le RBAC du jalon 1 (permissions granulaires `module.action`, contrôlées côté backend), en français, devise par défaut FCFA (XAF), montants stockés en minor unit. Aucun frontend.

## 2. Périmètre

### 2.1 Inclus

- `Unit` : unités de mesure (kg, L, pièce, boîte…)
- `ProductCategory` : catégories de produits finis
- `Product` (`is_finished=True`) : produits finis
- `RawMaterialCategory` : catégories de matières premières
- `RawMaterial` (`is_finished=False`) : matières premières

### 2.2 Exclu (jalons ultérieurs)

- Fournisseurs, contacts, références fournisseurs (jalon Achats)
- Emballage en tant que table (un simple champ libre suffit côté produit)
- Stock, lots, mouvements, valorisation du stock, coût moyen réel (jalon Stock)
- Recettes / MRP (jalon Recettes)
- Frontend (jalon frontend dédié)

## 3. Modèle de données

Conventions transverses (cohérentes avec les modèles du jalon 1) : `id` **Integer autoincrement PK**, `created_at`/`updated_at` (via `TimestampMixin`), suppression logique via `is_active` + `deactivated_at`, montants `NUMERIC` en minor unit. Toute table porte `is_active BOOLEAN NOT NULL DEFAULT true`.

### 3.1 `Unit`
| colonne | type | contrainte |
|---|---|---|
| id | integer | PK, autoincrement |
| code | varchar(20) | UNIQUE, non null |
| label | varchar(80) | non null |
| is_active | boolean | default true |
| created_at / updated_at / deactivated_at | timestamptz | |

### 3.2 `ProductCategory`
| colonne | type | contrainte |
|---|---|---|
| id | integer | PK, autoincrement |
| code | varchar(30) | UNIQUE, non null |
| label | varchar(120) | non null |
| description | text | nullable |
| is_active | boolean | default true |
| created_at / updated_at / deactivated_at | timestamptz | |

### 3.3 `Product`
| colonne | type | contrainte |
|---|---|---|
| id | integer | PK, autoincrement |
| reference | varchar(40) | UNIQUE, non null |
| label | varchar(160) | non null |
| category_id | uuid | FK → product_categories, nullable |
| unit_id | uuid | FK → units, non null |
| sale_price | numeric(14,2) | ≥ 0, non null, minor unit (XAF) |
| packaging | varchar(80) | nullable (libre) |
| stock_min | numeric(14,2) | ≥ 0, default 0 |
| stock_alert | numeric(14,2) | ≥ 0, default 0 |
| is_finished | boolean | true (rail produit fini) |
| is_active | boolean | default true |
| created_at / updated_at / deactivated_at | timestamptz | |

### 3.4 `RawMaterialCategory`
Même structure que `ProductCategory` (code unique, label, description, is_active).

### 3.5 `RawMaterial`
Mêmes colonnes que `Product` (reference unique, label, category_id → raw_material_categories, unit_id, purchase_price au lieu de sale_price, packaging nullable, stock_min, stock_alert) avec `is_finished=False`.

> Nota : `Product` et `RawMaterial` sont des tables **séparées** (pas d'héritage table-per-class) pour rester simples et explicites côté référentiel ; le champ `is_finished` est conservé pour tracer la nature, en cohérence avec la spec globale.

## 4. Permissions

Nouvelles permissions ajoutées à la registry (`ensure_base_data`) et au seed, pour chaque module `M ∈ {product, raw_material, product_category, raw_material_category, unit}` :

- `M.read`, `M.create`, `M.update`, `M.delete`

**Attribution par rôle (seed, mise à jour idempotente)** :

| Rôle | read | create/update/delete |
|---|---|---|
| ADMINISTRATEUR | ✓ | ✓ (tous modules) |
| RESPONSABLE_PRODUCTION | ✓ | product.*, product_category.* |
| MAGASINIER | ✓ | raw_material.*, raw_material_category.*, unit.* |
| RESPONSABLE_QUALITE | ✓ | — |
| COMPTABLE | ✓ | unit.* (lecture seule) |
| DIRECTEUR | ✓ | — |
| COMMERCIAL | ✓ product.* (lecture seule) | — |
| OPERATEUR | — | — |

> Détail fin de la matrice décidé à la planification (PLAN.md) ; la règle : contrôle strict backend, moindre privilège.

## 5. Règles métier

1. Code/référence unique par module → `409 DUPLICATE_*` (`DUPLICATE_UNIT`, `DUPLICATE_PRODUCT_CATEGORY`, `DUPLICATE_PRODUCT`, `DUPLICATE_RAW_MATERIAL_CATEGORY`, `DUPLICATE_RAW_MATERIAL`).
2. `prix ≥ 0`, `stock_min ≥ 0`, `stock_alert ≥ 0` ; sinon `422 VALIDATION_ERROR`.
3. `libellé ≥ 1` caractère ; `code/reference ≥ 1` ; validation marshmallow.
4. **Suppression logique** : `DELETE` n'efface pas ; pose `is_active=false` + `deactivated_at=now`. Réactivation via `POST /{module}/{id}/reactivate` (permission `M.update`).
5. **Contrainte d'usage** : impossible de désactiver/supprimer une catégorie (produit ou matière) si des références y sont rattachées → `409 CATEGORY_IN_USE`.
6. Auditer toute écriture (`create`, `update`, `delete`, `reactivate`) via le hook `audit(...)` (acteur = JWT, module = référentiel concerné).

## 6. API REST (`/api/v1`)

Groupes, tous sous `require_permission(M.read)` en lecture et `M.create/update/delete` en écriture :

- `GET/POST /api/v1/products`
- `GET/PUT/DELETE /api/v1/products/{id}` , `POST /api/v1/products/{id}/reactivate`
- `GET/POST /api/v1/raw-materials` , `GET/PUT/DELETE /raw-materials/{id}`
- `GET/POST /api/v1/product-categories`, `GET/PUT/DELETE /product-categories/{id}` (+ /activate)
- `GET/POST /api/v1/raw-material-categories`, `GET/PUT/DELETE /{id}`
- `GET/POST /api/v1/units`, `GET/PUT/DELETE /{id}` (+ /activate)

Conventions : pagination `page`/`limit` (+ validation 422 hors bornes), recherche `q`, filtre `is_active`, tri `sort` (ex. `label`), réponse paginée `{items, page, limit, total}`. Lecture inclut les champs liés sérialisés (catégorie, unité). Erreurs homogènes `{success:false, error:{code,message,details}}`.

`DELETE` d'une référence retourne `200` avec le corps `{success:true, data:{...objet is_active=false}}` ; toute référence désactivée reste listable avec `?is_active=false`.

## 7. Seed de démonstration (idempotent)

- **Unités** : KG, L, PIECE, BOITE
- **Catégories produits** : Pains, Viennoiseries, Gâteaux, Biscuits, Friandises
- **Produits** : Pain classique, Baguette, Pain complet, Croissant, Gâteau chocolat, Madeleine, Biscuit sablé
- **Catégories matières** : Farine, Sucres & Édulcorants, Levures, Œufs & Laitages, Matières grasses, Cacao & Chocolat
- **Matières** : Farine de blé, Sucre, Sucre glace, Sel, Levure boulangère, Œufs, Beurre, Lait, Chocolat noir, Cacao en poudre

## 8. Tests

- **Unitaire (SQLite mémo)** : validation schémas (prix négatif, libellé vide), règles service (unicité, catégorie en usage, soft delete).
- **Intégration (PostgreSQL de test via fixtures jalon 1)** : CRUD complet sur chaque module ; RBAC (401 non-auth, 403 mauvais rôle, 409 unicité, 422 validation, soft delete ≠ purge, reactivate) ; seed idempotent ; cohérence pagination/recherche/tri.
- **Sécurité** : accès non authentifié refusé, permission absente refusée, aucune fuite de champs hors schéma (mass assignment → 422).

## 9. Critères d'acceptation

- Les 5 référentiels sont CRUD via l'API, en lecture/écriture selon le rôle.
- Unité/catégorie/produit/matière : code unique refusé (409) ; prix négatif refusé (422).
- Désactivation d'une catégorie en usage refusée (409) ; désactivation d'une référence = logique, réactivation possible.
- Toute écriture audité.
- Seed de démo idempotent ; suite complète verte, zéro warning.

## 10. Hors périmètre / rappels

- Pas de frontend, pas de fournisseurs, pas de stock, pas de coût moyen réel.
- Valeurs par défaut : barème XAF minor unit; aucune règle fiscale hardcodée.
- Aucune librairie ajoutée sans nécessité (réutiliser les patterns du jalon 1 : schemas, services, routes, `require_permission`, `audit`).