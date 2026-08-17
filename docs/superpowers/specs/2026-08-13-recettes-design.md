# Spec — Jalon 5 : Recettes & Moteur de calcul des besoins

**Date :** 2026-08-12
**Statut :** Validé par l'utilisateur (séquence cycle métier)
**Dépend de :** jalon 2 (référentiels Produit/Matière/Unité), jalon 4 (stock : `material_stock`, `material_available`)
**Préparation pour :** jalon 6 (Production/OF qui consommera `compute_requirements`) et jalon 11 (Comptabilité : fiches de coûts, analytique)

## 1. Objectif

Implémenter un **moteur de recettes versionnées** et un **moteur de calcul des besoins (MRP)** : une recette définit les ingrédients et quantités pour un rendement donné ; le système calcule automatiquement les quantités nécessaires pour toute production cible, et vérifie la disponibilité du stock de matières. Les recettes sont **immuables dans le temps** : toute modification passe par une **nouvelle version** ; une version publiée n'est jamais modifiée rétroactivement (§11, §12, §13 du prompt maître).

## 2. Portée

### 2.1 Inclus
- `Recipe` (en‑tête : produit cible, code, statut) + `RecipeVersion` (version immuable, rendement, temps, température, instructions) + `RecipeIngredient` (matière, quantité pour le rendement, pertes théoriques)
- **Versionnage** : version courante (`current`), versions archivées ; édition → nouvelle version draft ; publication → la draft devient `current`, l'ancienne passée `archived`
- **Moteur de calcul des besoins** : `compute_requirements(version, target_qty)` → liste `{raw_material_id, qty}` selon `target_qty / yield × quantity × (1 + loss_pct/100)`
- **Contrôle de disponibilité** : vérifie `material_available(material_id)` pour chaque besoin ; résultats `ok`/`insufficient` avec montants et écarts
- API `/api/v1/recipes/*` (CRUD + version + requirements + availability), RBAC, tests, seed de recettes démo, docs

### 2.2 Exclu (jalons ultérieurs)
- Consommation effective et sorties de production (jalon 6)
- Coûts de revient et marges (jalon 11, analytique comptable)
- Validation des unités de conversion (rien entre matières et produit)

## 3. Modèle de données (`app/models/recipe.py`)

### 3.1 Enums
```python
class RecipeVersionStatus(PyEnum):
    DRAFT = "draft"           # version en cours d'édition (modifiable)
    CURRENT = "current"       # version de référence (immuable, active)
    ARCHIVED = "archived"     # ancienne version (immuable, historique)
```

### 3.2 `Recipe`
- `id`, `code` (unique, ex `R-PAIN-001`), `product_id` (FK products), `label` (nullable, libellé libre sinon celui du produit), `is_active` (soft‑delete)
- Relations : `versions` (cascade delete-orphan), `product`

Plusieurs recettes peuvent viser le même produit (variantes de recette) ; une seule version `current` par recette (`UNIQUE (recipe_id) WHERE status='current'`).

### 3.3 `RecipeVersion`
- `id`, `recipe_id` (FK recipes), `version` (String, ex `"1.0"`), `status` (enum, défaut draft)
- `yield_qty` (Numeric >0, quantité produite pour les ingrédients ci-dessous)
- `prep_minutes`, `cook_minutes` (Int, nullable), `temperature_c` (Numeric, nullable), `instructions` (Text, nullable)
- `created_at`, `updated_at`
- `ingredients` : relation `RecipeIngredient` (cascade delete-orphan)
- Immuable : `status in (CURRENT, ARCHIVED)` → aucune modification autorisée des lignes ni du header
- `can_edit()` → `status == DRAFT`

### 3.4 `RecipeIngredient`
- `id`, `version_id` (FK recipe_versions), `raw_material_id` (FK raw_materials), `quantity` (Numeric >0, quantité pour le rendement de la version), `loss_pct` (Numeric, défaut 0, pertes théoriques en %)
- `raw_material` relation

## 4. Couche service (`app/services/recipe_service.py`)

Fonctions transactionnelles, erreurs `AppError` en français, `audit()` sur les opérations critiques.

- `create_recipe(data)` → crée `Recipe` + `RecipeVersion(v1.0, status=draft)` + ses ingrédients. Validation : code unique, produit existe et `is_finished`, au moins un ingrédient, quantités > 0, `yield_qty > 0`, `loss_pct >= 0`.
- `update_recipe(recipe_id, data)` → met à jour l'en‑tête (`label`, `product_id` si cohérent + version current) et, si une version `draft` existe, ses ingrédients. S'il n'y a pas de draft, crée une **nouvelle version** de type « édition » (incrément). Jamais de modification d'une version `current`/`archived`.
- `publish_recipe(recipe_id, version_id=None)` → lève la draft version sélectionnée (ou la seule draft) au statut `current` ; archive l'ancienne current. Immuable ensuite.
- `version_recipe(recipe_id, data=None)` → copie la version `current` en nouvelle `draft` (numéro de version incrémenté, ex `1.0 → 1.1` — utilisée pour préparer une évolution).
- `get_recipe(recipe_id, include_archived=False)` / `list_recipes(...)` → lecture avec version current + ingrédients.
- `compute_requirements(recipe_id | version_id, target_qty, version=None)` → pour chaque ingrédient : `need = target_qty / version.yield_qty × ingredient.quantity × (1 + loss_pct/100)`. Retourne une liste `{raw_material_id, reference, label, unit_code, quantity, need_decimal}` (Decimal conservé, arrondi à 3 décimales pour l'affichage).
- `check_availability(recipe_id | version_id, target_qty)` → appelle `compute_requirements` puis compare à `stock_service.material_available(material_id)`. Retourne `{ok: bool, items: [{raw_material_id, reference, label, needed, available, status: ok|insufficient, shortfall}]}`.
- `_next_version_number(current)` → incrémente la dernière partie du numéro de version (`1.0 → 1.1`, `1.x → 1.(x+1)`) en s'appuyant sur le numéro le plus haut existant pour la recette.

Note : `material_available` du jalon 4 renvoie actuellement le solde global (les lots `blocked` ne sont pas utilisés tant que le jalon qualité n'applique pas l'enforcement, dette reportée).

## 5. Intégration & préparation production (jalon 6)

Le jalon 6 consommera :
- `recipe_service.compute_requirements(version, target_qty)` pour générer les lignes de consommation d'un OF ;
- `recipe_service.get_current_version(recipe_id)` pour figer la recette au moment de l'OF (copie dans `production_order_lines` via la version — garantie d'immutabilité historique).

Un `RecipeVersion` une fois `current` ne change jamais de contenu : toute correction passe par `publish_recipe` d'une nouvelle version.

## 6. API (`/api/v1/recipes`) & RBAC

Permissions (déjà présentes dans `permissions.py`) : `recipe.read`, `recipe.create`, `recipe.update`, `recipe.version`.

| Méthode & chemin | Rôle | Permission |
|---|---|---|
| GET `/recipes?search=&status=` | liste recettes + version current | `recipe.read` |
| POST `/recipes` | créer recette + v1.0 draft | `recipe.create` |
| GET `/recipes/<id>` | détail (version current + ingrédients) | `recipe.read` |
| GET `/recipes/<id>/versions/<version_id>` | détail version archivée/current | `recipe.read` |
| PUT `/recipes/<id>` | éditer en‑tête + draft actuelle (ou créer nouvelle draft) | `recipe.update` |
| POST `/recipes/<id>/publish` | publier draft → current | `recipe.version` |
| POST `/recipes/<id>/versions` | copier current → nouvelle draft | `recipe.version` |
| POST `/recipes/<id>/requirements` | `{target_qty}` → liste des besoins calculés | `recipe.read` |
| POST `/recipes/<id>/availability` | `{target_qty}` → disponibilité stock | `recipe.read` |

RBAC (vérifier dans `ROLE_DEFAULT_PERMISSIONS` — `RESPONSABLE_PRODUCTION` a déjà `recipe.*` ; `OPERATEUR`/`*` lecture via `recipe.read` seulement si défini) :
- Ajouter `recipe.read` à **DIRECTEUR** (déjà via `READ_ALL`) et à **OPERATEUR** (lecture seule, pour consultation en atelier).
- `RESPONSABLE_PRODUCTION` : `recipe.read/create/update/version` (déjà configuré — à confirmer).

Conventions d'erreurs : JSON `{success, error:{code, message, details}}`, codes :
- `RECIPE_NOT_FOUND` (404), `RECIPE_VERSION_NOT_FOUND` (404), `RECIPE_NOT_VERSIONABLE` (409, ex publication quand aucune draft), `RECIPE_VERSION_LOCKED` (409, édition d'une version immuable), `DUPLICATE_INGREDIENT` (422, même matière 2× dans une version), `INVALID_TARGET_QUANTITY` (422), `INVALID_RECIPE_CODE` (409 via unicité)

## 7. Tests

- `test_recipe_models.py` : contraintes (quantité > 0, yield > 0, loss ≥ 0), unicité de la version current par recette, immutabilité (modification interdite si non-draft).
- `test_recipe_service.py` :
  - `compute_requirements` : `100 pains → 25 kg farine` ; `1000 pains → 250 kg` ; prise en compte des pertes (`loss_pct`)
  - Versionnage : édition → nouvelle draft, ancienne current archivée lors du publish ; méthode `_next_version_number`
  - Immutabilité : `update_recipe` rejeté sur version current/locked (409)
  - `check_availability` : matière en stock suffisant → ok ; insuffisant → `insufficient` avec `shortfall`
- `test_recipe_api.py` :
  - CRUD complet (`create → 201`, `get → 200`, `put`, `publish`, `versions`)
  - `/requirements` et `/availability` avec `target_qty`
  - RBAC : resp_prod autorisé (create/update/version), operateur lecture seule, 403 sur écriture
  - Validation : quantité cible ≤ 0 → 422, matériel inconnu → 422
- `test_seed.py` : recettes démo créées (au moins « Pain classique » relié au produit `P-PAIN-001` avec farine/sel/levure)

## 8. Seed de démonstration

Dans `seed_service.py`, ajouter `_seed_recipes()` (idempotent) :
- Pain classique (`R-PAIN-001` → produit `P-PAIN-001`) : rendement **100 pains** ; farine 25 kg, sel 0,3 kg, sucre 0,5 kg, levure 0,5 kg, eau 15 L (perte 5 % sur farine) — version `1.0` publiée `current`
- Croissant (`R-VIEN-001` → produit `P-VIEN-001`) : rendement **50 pièces** ; farine 5 kg, beurre 1,5 kg, lait 2 L, levure 0,2 kg — version `1.0` current

## 9. Documentation
- Section « Recettes & Calcul des besoins (jalon 5) » dans `docs/ARCHITECTURE.md`
- Plan d'implémentation jalon 5

## 10. Critères d'acceptation
- Une recette est liée à un produit fini et contient des ingrédients matières
- `compute_requirements(1000 pains)` retourne les besoins proportionnels au rendement
- Les pertes théoriques sont intégrées au besoin
- `check_availability` signale les matières insuffisantes (`shortfall`)
- Le versionnage garantit l'immutabilité des versions publiées
- RBAC respecté ; suite complète verte