# Spec — Jalon 07 : Traçabilité

**Date :** 2026-08-13
**Statut :** Spécification (en attente de validation utilisateur)
**Dépend de :** jalon 04 (stock : `StockBatch`, `StockMovement`), jalon 06 (production : `ProductionOrder`, `ProductionConsumption`, `ProductionOutput`)
**Préparation pour :** jalon 08 (qualité : blocage non conformité, rappels), jalon 09 (ventes/livraison : expédition par lot produit)

## 1. Objectif

Mettre en place la **traçabilité bidirectionnelle** des lots, exigée par le cahier des charges (#16 « Lots et traçabilité » et #17 « Production »), pour répondre à la demande utilisateur : « traçabilité (lot matière - OF - lot produit) ».

Le système doit permettre de remonter et descendre le graphe de fabrication :

- **Traçabilité ascendante (upstream / montante)** — à partir d'un **lot produit fini**, retrouver tous les **lots matières** qui l'ont composé et l'(les) **OF** correspondant(s) (jusqu'au fournisseur via `StockBatch.supplier_id`).
- **Traçabilité descendante (downstream / aval)** — à partir d'un **lot matière**, retrouver tous les **lots produits** dans lesquels il a été utilisé (et, en aval, jusqu'aux expéditions — jalon 09).

La traçabilité s'appuie sur le lien déjà créé par la production : un `ProductionOrder` consomme des lots matières (`ProductionConsumption.batch_id`) et produit des lots finis (`ProductionOutput.batch_id`). Ce lien OF ↔ lots est la **clé de voûte** de la traçabilité ; aucune table de liaison redondante n'est créée (§3).

## 2. Portée

### 2.1 Inclus
- Extension du modèle `StockBatch` pour représenter **indifféremment** un lot matière ou un lot produit fini, et le lier à son OF.
- Dérivation du graphe de traçabilité à partir des `ProductionConsumption` / `ProductionOutput` existants (jalon 06) — **pas de duplication de données**, pas de table `TraceabilityLink` séparée.
- Services : `upstream_trace`, `downstream_trace`, `trace_by_order`, `impact_of_blocked_batch`.
- Endpoints de consultation en lecture seule (`/api/v1/traceability/...`).
- Blocage en **cascade** des lots produits dérivés lorsqu'un lot matière est déclaré non conforme (prise en compte du champ `StockBatch.blocked` introduit au jalon 04, enforcement effectif au jalon 08).
- RBAC backend, audit des actions de blocage, tests pytest.

### 2.2 Exclu (jalons ultérieurs)
- **Qualité elle-même** (contrôles, non-conformités, rappels clients) → jalon 08. Ce jalon fournit uniquement le **mécanisme de calcul d'impact** (`impact_of_blocked_batch`) et l'application du flag `blocked` en cascade ; le déclenchement métier (décision qualité) reste au jalon 08.
- Saisie des consommations/sorties de production (appartient au jalon 06).
- Expédition par lot vers le client (traçabilité aval jusqu'au client) → jalon 09 (ventes/livraison).
- Tableau de bord de rappel / retrait produit → jalon 08.

## 3. Modèle de données

### 3.0 Principe : pas de table de liaison redondante

L'approche retenue est de **ne pas** créer de table `TraceabilityLink`. Le graphe de traçabilité est **dérivé** à la volée depuis :
- `ProductionConsumption` (`batch_id` = lot matière consommé, `production_order_id`) ;
- `ProductionOutput` (`batch_id` = lot produit fini généré, `production_order_id`).

Un `ProductionOrder` constitue le **nœud de jonction** : ses consommations pointent vers les lots matières (amont), ses sorties pointent vers les lots produits (aval). On ne stocke donc qu'une seule source de vérité (les mouvements de production), conformément à la règle « stock = mouvements » du jalon 04 et sans doublon.

### 3.1 Extension de `StockBatch` (modèle `app/models/stock.py`)

Aujourd'hui `StockBatch` porte `material_id` (FK `raw_materials`) et représente uniquement des lots matières. Pour représenter aussi les lots produits finis générés par `ProductionOutput`, on ajoute :

| Colonne | Type | Contrainte | Description |
|---|---|---|---|
| `product_id` | `Integer FK products.id` | `nullable`, `index=True` | Produit fini concerné **si** c'est un lot produit. `NULL` pour un lot matière. |
| `production_order_id` | `Integer FK production_orders.id` | `nullable`, `index=True` | OF ayant généré ce lot produit. `NULL` pour un lot matière (ou lot matière reçu en achat). |
| `parent_batch_id` | `Integer FK stock_batches.id` | `nullable`, `index=True` | Pour les **demi-produits** : lot « produit » qui a ensuite été consommé comme matière dans un OF ultérieur (traçabilité multi-niveaux). `NULL` sinon. |

Règle d'intégrité (à faire respecter par le service, CHECK impossible sur FK croisées) : **exactement un** de `material_id` / `product_id` est non nul (`material_id` pour lot matière, `product_id` pour lot produit fini).

Propriété calculée (pas de colonne) :

```python
@property
def is_finished(self) -> bool:
    return self.product_id is not None
```

`reference` conserve le format `LOT-...` (jalon 04). Les lots produits finis utiliseront un préfixe aligné, ex `LOT-PAIN-YYYYMMDD-005` (cf. #16 du cahier des charges), généré au jalon 06 dans `ProductionOutput`.

Index ajoutés (performance des parcours récursifs) :
- `ix_stock_batches_product` sur `product_id`
- `ix_stock_batches_production_order` sur `production_order_id`
- `ix_stock_batches_parent` sur `parent_batch_id`
- `ix_stock_batches_blocked` sur `blocked` (déjà présent en partie via le champ, indexé explicitement pour les requêtes de cascade)

`migration` : une seule révision Alembic `20260813_stock_batch_finished` ajoutant les 3 colonnes + index (aucune rupture avec le jalon 04 ; `material_id` reste obligatoire pour les lots matières existants).

### 3.2 Modèles de production (rappel, définis au jalon 06 — champs pertinent pour la traçabilité)

`ProductionConsumption` (`app/models/production.py`) :
- `id`, `production_order_id` (FK, `index=True`), `batch_id` (FK `stock_batches.id`, lot matière consommé, `index=True`), `raw_material_id` (FK, info redondante pratique), `quantity` (Numeric > 0), `consumed_at`, `notes`.

`ProductionOutput` (`app/models/production.py`) :
- `id`, `production_order_id` (FK, `index=True`), `batch_id` (FK `stock_batches.id`, lot produit fini généré, `index=True`, `unique=True` — un lot produit ne résulte que d'une sortie), `product_id` (FK), `quantity` (Numeric > 0), `produced_at`, `notes`.

`ProductionOrder` (`app/models/production.py`) :
- `id`, `reference` (`OF-YYYYMMDD-XXXX`), `recipe_id`/`recipe_version_id`, `status`, `produced_qty`, `production_order_id` pour la traçabilité indirecte via ses consommations/sorties.

### 3.3 Graphe de traçabilité (sémantique)

- **Nœud** = `StockBatch` (matière ou produit fini).
- **Arc amont→aval** = `(ProductionConsumption.batch_id) --production_order--> (ProductionOutput.batch_id)`.
- Parcours récursif (BFS itératif côté service) pour remonter/descendre plusieurs niveaux (cas des demi-produits : un lot produit fini d'un OF devient `material` d'un OF suivant via `parent_batch_id`).

## 4. Couche service (`app/services/traceability_service.py`)

Fonctions transactionnelles, **lecture seule** pour les parcours, **écriture** pour le blocage. Erreurs via `AppError` (JSON `{success, error:{code, message, details}}`). Toute action sensible appelle `audit()`.

### 4.1 `upstream_trace(batch_id, max_depth=50)`
- Vérifie l'existence du lot (sinon `BATCH_NOT_FOUND` 404).
- Si le lot est un lot matière « racine » (aucune consommation amont), retourne un arbre réduit à lui-même.
- Sinon, remonte : pour le lot donné (produit fini), trouve les `ProductionOutput` le référençant → leurs `production_order_id` → toutes les `ProductionConsumption` de ces OF → lots matières consommés. Récursion sur chaque lot matière qui serait lui-même un produit fini (`parent_batch_id` / `product_id` non nul) jusqu'à `max_depth`.
- Retourne une structure arborescente :

```python
{
  "batch": <StockBatch.to_dict()>,
  "production_orders": [<ProductionOrder.to_dict()>, ...],
  "components": [
     {"batch": <matière>, "quantity_used": <Decimal>,
      "supplier": <Supplier.to_dict()|None>, "upstream": <récursion>}, ...
  ]
}
```

### 4.2 `downstream_trace(batch_id, max_depth=50)`
- Vérifie l'existence (sinon `BATCH_NOT_FOUND` 404).
- Descends : pour le lot donné (matière), trouve les `ProductionConsumption` le référençant → leurs `production_order_id` → tous les `ProductionOutput` de ces OF → lots produits finis. Récursion sur chaque lot produit qui est ensuite consommé (demi-produit) jusqu'à `max_depth`.
- Retourne :

```python
{
  "batch": <StockBatch.to_dict()>,
  "used_in": [
     {"production_order": <OF>, "output_batch": <produit>,
      "quantity_produced": <Decimal>, "downstream": <récursion>}, ...
  ]
}
```

### 4.3 `trace_by_order(order_id)`
- Vérifie l'existence de l'OF (sinon `PRODUCTION_ORDER_NOT_FOUND` 404).
- Retourne le bilan complet : `inputs` (tous les `ProductionConsumption` → lots matières avec quantités) et `outputs` (tous les `ProductionOutput` → lots produits avec quantités), permettant de visualiser « cet OF a consommé X lots et produit Y lots ».

### 4.4 `impact_of_blocked_batch(batch_id, apply=False, reason=None, user_id=None)`
- Calcule l'**impact en cascade** si le lot `batch_id` (matière) est déclaré non conforme : tous les lots produits finis atteignables en aval via `downstream_trace` doivent être bloqués.
- Si `apply=False` (défaut) : retourne la **liste** des lots produits impactés (`[{batch_id, reference, product_id, level}]`) **sans** modifier la base — utilisé par le jalon 08 pour l'écran de décision qualité et l'estimation d'un rappel.
- Si `apply=True` : pose `blocked=True` sur tous les lots impactés (et sur le lot déclencheur) dans une transaction, avec `audit()` par lot (`action="traceability.block_cascade"`, `details={order_id, reason, source_batch_id}`). Respecte l'idempotence (un lot déjà `blocked` n'est pas ré-audité).
- Sécurité anti-boucle : `max_depth` borné ; si dépassé, lève `TRACE_DEPTH_EXCEEDED` (422) plutôt que de boucler indéfiniment.

### 4.5 Codes erreur `AppError` (conventions)
- `BATCH_NOT_FOUND` (404) — lot inexistant.
- `PRODUCTION_ORDER_NOT_FOUND` (404) — OF inexistant.
- `TRACE_DEPTH_EXCEEDED` (422) — graphe plus profond que `max_depth` (protection récursion).
- `INVALID_BLOCK_REASON` (422) — `reason` vide lors d'un `apply=True`.
- `BLOCK_NOT_ALLOWED` (403) — tentative de blocage sans permission `quality.block` (voir §6).

## 5. Intégration avec les autres couches

### 5.1 Stock (jalon 04)
- `StockBatch` étendu (§3.1). Le champ `blocked` (déjà présent jalon 04, non enforce) devient **effectif** : le jalon 08 l'interdira aux sorties/ventes, et ce jalon 07 fournit le calcul d'impact qui le pose en cascade.
- `StockMovement` de type `PRODUCTION_CONSUME` / `PRODUCTION_OUTPUT` reste la source des quantités consommées/produites (cohérence « stock = mouvements »).

### 5.2 Production (jalon 06)
- `ProductionOutput.create` (jalon 06) doit **renseigner** `StockBatch.product_id`, `production_order_id` et `reference` (`LOT-...`) lors de la génération du lot produit fini — sinon la traçabilité descendante ne peut pas démarrer. Ce jalon 07 documente cette contrainte d'interface pour le jalon 06.
- `ProductionConsumption.create` (jalon 06) doit renseigner `batch_id` (lot matière) — déjà prévu.

### 5.3 Qualité (jalon 08)
- `impact_of_blocked_batch(apply=True)` est l'API métier que le jalon 08 appellera depuis l'écran de déclaration de non-conformité. Le blocage en aval (rappel produit) sera orchestré par le jalon 08 au-dessus de cette primitive.

### 5.4 Ventes / Livraison (jalon 09)
- `downstream_trace` servira à prouver, pour un lot produit expédié, quels clients/lots sont concernés en cas de rappel (jonction avec les `Sale`/`Delivery` du jalon 09, hors périmètre ici).

## 6. API (`/api/v1/traceability`) & RBAC

Blueprint `app/routes/traceability.py`, enregistré sur l'app Flask. Toutes les routes sont en **lecture seule** sauf le blocage en cascade (écriture, permission qualité).

| Méthode & chemin | Description | Permission | Rôle typique |
|---|---|---|---|
| `GET /traceability/batch/<id>/upstream` | `upstream_trace` | `traceability.read` | responsable_production, responsable_qualite, admin |
| `GET /traceability/batch/<id>/downstream` | `downstream_trace` | `traceability.read` | idem |
| `GET /traceability/order/<id>` | `trace_by_order` | `traceability.read` | idem |
| `GET /traceability/batch/<id>/block-impact` | `impact_of_blocked_batch(apply=False)` | `traceability.read` | responsable_qualite, admin |
| `POST /traceability/batch/<id>/block-cascade` | `impact_of_blocked_batch(apply=True)` | `quality.block` | responsable_qualite, admin |

Permissions à déclarer dans `permissions.py` :
- `traceability.read` (lecture seule) — ajoutée à `RESPONSABLE_PRODUCTION`, `RESPONSABLE_QUALITE`, `ADMINISTRATEUR`, `DIRECTEUR` (via `READ_ALL`), et `MAGASINIER`/`OPERATEUR` en lecture pour consultation atelier (optionnel).
- `quality.block` existe déjà (jalon qualité) ; c'est la permission requise pour `block-cascade`.

RBAC (côté backend obligatoire) : chaque route protégée par `@jwt_required()` + `@permission_required("traceability.read")`. Réponse 403 `FORBIDDEN` si rôle non autorisé.

Réponses :
- Succès → `200` avec `{success: true, data: {...}}`.
- Lot/OF inconnu → `404` `BATCH_NOT_FOUND` / `PRODUCTION_ORDER_NOT_FOUND`.
- Profondeur dépassée → `422` `TRACE_DEPTH_EXCEEDED`.

Swagger/flasgger : chaque endpoint documenté (tags `Traçabilité`), paramètres `id`, `max_depth` (query, défaut 50), et schémas de sortie arborescents.

## 7. Tests (pytest)

`tests/test_traceability_service.py` et `tests/test_traceability_api.py` :

- **Montée (upstream)** : créer 2 lots matières (farine `LOT-FAR-...`, levure `LOT-LEV-...`) + 1 OF qui les consomme et produit 1 lot produit (`LOT-PAIN-...`) ; `upstream_trace(lot_pain)` renvoie les 2 lots matières et l'OF.
- **Descente (downstream)** : `downstream_trace(lot_farine)` renvoie le lot pain via l'OF.
- **Multi-niveaux** : un OF produit un demi-produit (`LOT-DEMI-...`, `product_id` + `parent_batch_id`), un second OF consomme `LOT-DEMI-...` et produit `LOT-FINAL-...` ; `upstream_trace(LOT-FINAL)` remonte jusqu'aux lots matières racines ; `downstream_trace(lot_matiere_racine)` atteint `LOT-FINAL`.
- **trace_by_order** : un OF avec 2 consommations + 1 sortie → `inputs` (2) et `outputs` (1) corrects.
- **Cascade blocage** : `impact_of_blocked_batch(lot_farine, apply=False)` liste `LOT-PAIN` (et `LOT-FINAL` si chaîné) sans modifier la base ; `apply=True` pose `blocked=True` sur tous les lots impactés et le déclencheur, avec `audit()` ; relecture `blocked` vérifiée ; idempotence (2e appel ne crée pas de doublon d'audit).
- **Limites** : lot inexistant → `BATCH_NOT_FOUND` ; `max_depth` trop petit sur graphe profond → `TRACE_DEPTH_EXCEEDED`.
- **API** : RBAC — `responsable_production` lit (200), `OPERATEUR` sans `traceability.read` → 403, `responsable_qualite` peut `block-cascade` (200), `MAGASINIER` sans `quality.block` → 403 sur `block-cascade`.
- **Seed** (`tests/test_seed.py` ou dédié) : un scénario démo « Pain classique » chaînant réception → OF → lot produit, permettant de valider un parcours amont/aval de bout en bout.

## 8. Sécurité

- **RBAC backend strict** : aucune autorisation côté frontend seule ; vérification `permission_required` sur chaque route (principe jalon 01).
- **Lecture seule par défaut** : les parcours ne modifient pas la base ; seule l'action `block-cascade` écrit, et uniquement avec `quality.block`.
- **Transactions** : `block-cascade` dans une transaction unique (intégrité de la cascade) ; `SELECT ... FOR UPDATE` sur les `stock_batches` impactés pour éviter une course avec des sorties de stock concurrentes (aligné avec `_apply_out_guarded` du jalon 04).
- **Anti-boucle** : `max_depth` borné, protection `TRACE_DEPTH_EXCEEDED` (graphes cycliques accidentels ne peuvent pas saturer le serveur).
- **Audit** : chaque blocage en cascade tracé via `audit()` (`action`, `details` incluant `source_batch_id`, `order_id`, `reason`, `user_id`) pour traçabilité réglementaire (pistes d'audit agroalimentaire).
- **Pas d'exposition de secrets** : les schémas de sortie ne renvoient que les champs métier (`to_dict()` existant), pas de données sensibles fournisseur au-delà du strict nécessaire.
- **Rate limiting** : les routes de lecture héritent du rate limiting global (Flask-Limiter, jalon 01) ; `block-cascade` peut recevoir une limite plus stricte.

## 9. Documentation
- Section « Traçabilité (jalon 07) » ajoutée à `docs/ARCHITECTURE.md` (modèle `StockBatch` étendu, service, API, RBAC).
- Référence croisée vers les jalons 04 (stock), 06 (production) et 08 (qualité) pour le blocage.

## 10. Critères d'acceptation
- Un lot produit fini remonte à tous ses lots matières et à son OF (amont vérifiable).
- Un lot matière descend à tous les lots produits qui l'ont utilisé (aval vérifiable).
- `trace_by_order` restitue inputs/outputs d'un OF.
- Blocage cascade : un lot matière non conforme bloque tous les lots produits dérivés, avec audit.
- RBAC respecté ; suite pytest verte de bout en bout.
