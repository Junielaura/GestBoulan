# Spec — Jalon 09 : Ventes (Clients / Commandes / Livraison)

**Date :** 2026-08-13
**Statut :** Spécification à valider
**Dépend de :** jalon 02 (référentiels Produit [is_finished, prix vente, stock_min/alert] / RawMaterial / Unit), jalon 04 (stock : `StockBatch`, `StockMovement`, `batch_qty`, `material_available`, mécanisme de réservation), jalon 08 (qualité : lot bloqué non expédiable)
**Préparation pour :** jalon 10 (Facturation — génère une facture depuis commande/livraison), jalon 12 (Frontend)

---

## 1. Objectif

Mettre en place le **module commercial complet** de l'ERP : gestion des clients, prise de commande de vente de produits finis, réservation du stock (garantie qu'un client réservé dispose bien des lots), préparation/expédition, et émission de bons de livraison (BL) qui consomment la réservation et génèrent les sorties de stock des produits finis. Le module garantit la **traçabilité des lots livrés**, le **refus d'expédition de lots bloqués par la qualité** (jalon 08), et la **cohérence du stock** (les BL produisent de vraies sorties `StockMovement` OUT). Il prépare la facturation (jalon 10) en liant facture → commande/livraison.

---

## 2. Portée

### 2.1 Inclus
- `Customer` (client) : particuliers, grossistes, supermarchés, restaurants, hôtels, boutiques, distributeurs, entreprises.
- `SalesOrder` (commande de vente) avec cycle de vie `BROUILLON → VALIDÉE → RÉSERVÉE → EN_PRÉPARATION → PRÊTE → EXPÉDIÉE → LIVRÉE`, remises, taxes, dates.
- `SalesOrderItem` : produit fini, quantité, prix unitaire, remise, taxe, lot réservé.
- `Delivery` (bon de livraison / BL) `BL-YYYYMMDD-XXXX` et `DeliveryItem` (consomme la réservation, lie lot + quantité).
- **Mécanisme de réservation de stock** documenté au §3.8, appliqué à la transition `VALIDÉE → RÉSERVÉE`.
- Cycle de vie commande : transitions, gardes, commandes partielles (reliquats), création de BL partiel.
- API `/api/v1/sales/*` (clients, commandes, livraisons), RBAC, schémas marshmallow, tests, seed de démo, docs.
- Intégration stock (réservation + sortie produit fini via `stock_service`), qualité (lot bloqué), recettes (produit fini), facturation (jalon 10).

### 2.2 Exclu (jalons ultérieurs)
- **Facturation** (Invoice / CreditNote / Payment) → **jalon 10** (le présent jalon ne crée que la commande et le BL ; la facture est générée *depuis* la livraison/commande).
- **Comptabilité / écritures** → jalon 11.
- Gestion des retours clients (avoir) → jalon 10/11.
- Pricing complexe (grilles tarifaires, remises par quantité) → hors périmètre (remise simple par ligne + remise globale).
- E-commerce / portail client → hors périmètre.

---

## 3. Modèle de données (`app/models/sales.py`)

Conventions respectées (jalons 1-5) : modèles SQLAlchemy 2 (type-mapped columns `Mapped[...]`), soft-delete (`is_active`, `deactivated_at`), audit (via `audit()` en service), suppression logique. Toutes les sommes monétaires en `Numeric(12,2)`, quantités en `Numeric(12,3)`.

### 3.1 Enums

```python
class CustomerType(PyEnum):
    PARTICULIER = "particulier"
    GROSSISTE = "grossiste"
    SUPERMARCHE = "supermarche"
    RESTAURANT = "restaurant"
    HOTEL = "hotel"
    BOUTIQUE = "boutique"
    DISTRIBUTEUR = "distributeur"
    ENTREPRISE = "entreprise"

class CustomerStatus(PyEnum):
    ACTIF = "actif"
    INACTIF = "inactif"
    BLOQUE = "bloque"          # bloqué (ex. crédit dépassé)

class SalesOrderStatus(PyEnum):
    BROUILLON = "brouillon"
    VALIDEE = "validee"
    RESERVEE = "reservee"
    EN_PREPARATION = "en_preparation"
    PRETE = "prete"
    EXPEDIE = "expedie"
    LIVREE = "livree"

class DeliveryStatus(PyEnum):
    BROUILLON = "brouillon"
    PREPARATION = "preparation"
    EXPEDIEE = "expediee"
    LIVREE = "livree"
    ANNULEE = "annulee"
```

### 3.2 `Customer`

| Champ | Type | Contraintes |
|---|---|---|
| `id` | PK Integer | |
| `name` | String(160) | NOT NULL, index |
| `customer_type` | Enum(CustomerType) | NOT NULL, défaut `PARTICULIER` |
| `phone` | String(40) | nullable |
| `email` | String(160) | nullable, CHECK format basique (contient `@`) |
| `address` | String(255) | nullable |
| `city` | String(100) | nullable, index |
| `payment_terms` | String(60) | nullable (ex. `30J`, `À_RÉCEPTION`, `60J_FIN_MOIS`) |
| `credit_limit` | Numeric(12,2) | NOT NULL défaut 0 (0 = pas de crédit) |
| `status` | Enum(CustomerStatus) | NOT NULL défaut `ACTIF` |
| `is_active` | Boolean | défaut True (soft-delete) |
| `deactivated_at` | DateTime | nullable |
| `created_at` / `updated_at` | DateTime | auto |

Unicité : `UNIQUE(name, customer_type)` (un même nom de société peut exister selon type, mais pas en doublon strict) — à valider ; à défaut, unicité sur `email` lorsqu'il est renseigné (`UNIQUE(email) WHERE email IS NOT NULL`). Index sur `city`, `status`, `customer_type` pour filtres.

### 3.3 `SalesOrder`

| Champ | Type | Contraintes |
|---|---|---|
| `id` | PK Integer | |
| `reference` | String(40) | UNIQUE, `VTE-YYYYMMDD-XXXX`, index |
| `customer_id` | FK → customers.id | NOT NULL, `ondelete="RESTRICT"` (on ne supprime pas un client lié à des commandes) |
| `status` | Enum(SalesOrderStatus) | NOT NULL défaut `BROUILLON` |
| `order_date` | DateTime | NOT NULL défaut now |
| `validated_at` | DateTime | nullable |
| `reserved_at` | DateTime | nullable |
| `prepared_at` | DateTime | nullable |
| `shipped_at` | DateTime | nullable |
| `delivered_at` | DateTime | nullable |
| `global_discount` | Numeric(12,2) | NOT NULL défaut 0 (remise globale en montant) |
| `tax_rate` | Numeric(5,2) | NOT NULL défaut 0 (taux global optionnel, sinon taxe par ligne) |
| `notes` | Text | nullable |
| `is_active` | Boolean | défaut True |
| `created_at` / `updated_at` | DateTime | auto |

Relations : `customer`, `items` (cascade delete-orphan), `deliveries`. `customer_id` en `RESTRICT` : un client ne peut être désactivé (soft-delete) que s'il n'a pas de commande, sinon 409 `CUSTOMER_HAS_ORDERS`.

### 3.4 `SalesOrderItem`

| Champ | Type | Contraintes |
|---|---|---|
| `id` | PK Integer | |
| `order_id` | FK → sales_orders.id | NOT NULL, `ondelete="CASCADE"` |
| `product_id` | FK → products.id | NOT NULL, `ondelete="RESTRICT"` |
| `quantity` | Numeric(12,3) | NOT NULL, CHECK `> 0` |
| `unit_price` | Numeric(12,2) | NOT NULL, CHECK `>= 0` (copie du prix de vente au moment de la commande) |
| `line_discount` | Numeric(12,2) | NOT NULL défaut 0, CHECK `>= 0` |
| `tax_rate` | Numeric(5,2) | NOT NULL défaut 0, CHECK `>= 0` |
| `reserved_batch_id` | FK → stock_batches.id | nullable, `ondelete="SET NULL"` (lot réservé pour la ligne) |
| `reserved_qty` | Numeric(12,3) | nullable, qté réservée sur le lot ci-dessus |

Contraintes : `CHECK (quantity > 0)`, `CHECK (unit_price >= 0)`, `CHECK (line_discount >= 0)`, `CHECK (tax_rate >= 0)`. Unicité `(order_id, product_id)` pour éviter les doublons de ligne (422 `DUPLICATE_ORDER_LINE`). `product_id` doit pointer vers un `Product.is_finished = True` (sinon 422 `NOT_FINISHED_PRODUCT`). La quantité réservée ne peut dépasser `quantity`.

### 3.5 `Delivery`

| Champ | Type | Contraintes |
|---|---|---|
| `id` | PK Integer | |
| `reference` | String(40) | UNIQUE, `BL-YYYYMMDD-XXXX`, index |
| `order_id` | FK → sales_orders.id | NOT NULL, `ondelete="RESTRICT"` |
| `customer_id` | FK → customers.id | NOT NULL, `ondelete="RESTRICT"` (dénormlisé pour lecture BL indépendante) |
| `address` | String(255) | nullable (défaut adresse client) |
| `city` | String(100) | nullable |
| `delivery_date` | DateTime | NOT NULL défaut now |
| `deliverer` | String(120) | nullable (nom du livreur) |
| `vehicle` | String(80) | nullable (immat/livreur véhicule) |
| `status` | Enum(DeliveryStatus) | NOT NULL défaut `BROUILLON` |
| `is_active` | Boolean | défaut True |
| `created_at` / `updated_at` | DateTime | auto |

Relations : `order`, `customer`, `items` (cascade delete-orphan). Une commande peut avoir **plusieurs** BL (livraisons partielles). `order_id` en `RESTRICT` (ne pas supprimer une commande livrée).

### 3.6 `DeliveryItem`

| Champ | Type | Contraintes |
|---|---|---|
| `id` | PK Integer | |
| `delivery_id` | FK → deliveries.id | NOT NULL, `ondelete="CASCADE"` |
| `order_item_id` | FK → sales_order_items.id | NOT NULL, `ondelete="RESTRICT"` |
| `batch_id` | FK → stock_batches.id | NOT NULL, `ondelete="RESTRICT"` (lot livré — traçabilité) |
| `quantity` | Numeric(12,3) | NOT NULL, CHECK `> 0` |

Contraintes : `CHECK (quantity > 0)`. La somme des `DeliveryItem.quantity` pour une `order_item_id` ne peut dépasser `SalesOrderItem.quantity` (reliquat interdit de dépassement → 422 `DELIVERY_EXCEEDS_ORDER`). Le `batch_id` livré doit être le lot réservé (ou un lot du même produit fini) non bloqué.

### 3.7 Index & FK

- `sales_orders`: index `ix_sales_orders_reference` (unique), `ix_sales_orders_customer_id`, `ix_sales_orders_status`, `ix_sales_orders_order_date`.
- `sales_order_items`: index `ix_soi_order_id`, `ix_soi_product_id`, `ix_soi_reserved_batch_id`.
- `deliveries`: index `ix_deliveries_reference` (unique), `ix_deliveries_order_id`, `ix_deliveries_customer_id`, `ix_deliveries_status`.
- `delivery_items`: index `ix_di_delivery_id`, `ix_di_order_item_id`, `ix_di_batch_id`.
- FK `customer_id` sur `sales_orders`/`deliveries` : `RESTRICT`. FK `order_id` sur `deliveries` : `RESTRICT`. FK `order_id` sur `sales_order_items` : `CASCADE`. FK réservation/produit : `RESTRICT`/`SET NULL` comme ci-dessus.

### 3.8 MÉCANISME DE RÉSERVATION DE STOCK (choix retenu)

**Choix : réservation matérialisée par des `StockMovement` de type `RESERVATION` (et `RESERVATION_RELEASE`), sans solde stocké sur le lot.**

Justification : le principe du jalon 04 (« le stock = la somme des mouvements, aucun solde n'est stocké ») doit être préservé. Ajouter un champ `reserved_qty` dénormalisé sur `StockBatch` casserait ce principe et introduirait un risque de désynchronisation. On reste donc 100 % « mouvements ».

- Un nouveau `StockMovementType.RESERVATION` (et `RESERVATION_RELEASE`) est ajouté.
- Une réservation est un `StockMovement` avec `direction = IN` (entré « en attente »), `movement_type = RESERVATION`, `quantity` = qté réservée, lié au `batch_id`. Sa libération (annulation de la réservation) est un mouvement `RESERVATION_RELEASE` (`direction = OUT` pour annuler l'empreinte).
- Quantité **réservée** d'un lot : `reserved_qty(batch_id) = SUM(±quantity)` des mouvements de type réservation (IN positif, RELEASE négatif).
- **Disponible réel** d'un lot : `available = batch_qty(batch_id) - reserved_qty(batch_id)`.
- **Révision de `material_available`** (jalon 04) : `material_available(material_id)` retournera désormais `material_stock(material_id) - SUM(reserved_qty par lot de ce matériel)`. On ajoute `stock_service.reserved_qty(batch_id)` et `stock_service.available_qty(batch_id)`.

Impact sur les gardes de ventes :
- À `VALIDÉE → RÉSERVÉE`, `sales_service` appelle `stock_service.reserve_batch(batch_id, qty, reference, notes)` qui, **dans la même transaction et avec `SELECT ... FOR UPDATE` sur le lot** (`_lock_batch`), vérifie `available_qty(batch_id) >= qty` sinon lève `ConflictError(STOCK_INSUFFICIENT)`. Sinon il insère le mouvement `RESERVATION`.
- Si le lot est `blocked` (qualité, jalon 08), `reserve_batch` refuse immédiatement avec `ConflictError(BATCH_BLOCKED)` (lot bloqué non expédiable).
- À la **livraison** (`Delivery` → `EXPEDIEE`/`LIVREE`), `consume_reservation` : la sortie `OUT` du produit fini (`StockMovementType.OUT` / `SALE`) est insérée **et** un `RESERVATION_RELEASE` annule l'empreinte de réservation → le stock physique baisse, la réservation disparaît. La quantité livrée ne peut excéder la quantité réservée (gardes partielles/reliquats).
- Annulation d'une commande à l'état `RÉSERVÉE` → `RESERVATION_RELEASE` automatique de tous les lots réservés (transaction + `_lock_batch`).

Cela garantit : pas de stock négatif, pas de double-réservation en concurrence (FOR UPDATE), lots bloqués jamais réservés/expédiés.

---

## 4. Couche service (`app/services/sales_service.py`)

Fonctions transactionnelles, erreurs `AppError` (codes en français), `audit()` sur opérations critiques. Tous les montants en `Decimal`.

### 4.1 Clients — `customer_service` (ou section dans `sales_service`)
- `create_customer(data)` → validation (nom requis, email format, `credit_limit >= 0`), unicité nom+type (409 `DUPLICATE_CUSTOMER`). `audit("create", "sales", "Customer", ...)`.
- `update_customer(customer_id, data)` → màj champs ; refus si `email` dupliqué (409). `audit("update", ...)`.
- `soft_delete_customer(customer_id)` → refuse si commandes liées (409 `CUSTOMER_HAS_ORDERS`, via `ondelete=RESTRICT` + check préalable), sinon `is_active=False`, `deactivated_at=now`, `audit("delete", ...)`.
- `reactivate_customer(customer_id)`, `get_customer`, `list_customers(search, city, status, is_active)`.

### 4.2 Commandes
- `create_order(data)` → crée `SalesOrder(BROUILLON)` + `SalesOrderItem`. Règles : client existe et `status != BLOQUE`, produit `is_finished=True` (422 `NOT_FINISHED_PRODUCT`), `unit_price` copié depuis `Product.prix_vente` si non fourni, `quantity > 0`, unicité `(order_id, product_id)` (422 `DUPLICATE_ORDER_LINE`). Contrôle de crédit : si `customer.credit_limit > 0` et `montant_total > credit_limit` → 409 `CREDIT_EXCEEDED`.
- `update_order(order_id, data)` → autorisé uniquement en `BROUILLON` (409 `ORDER_NOT_DRAFT`).
- `validate_order(order_id)` → `BROUILLON → VALIDÉE`, `validated_at=now`. Garde : lignes non vides.
- `reserve_order(order_id)` → `VALIDÉE → RÉSERVÉE`. Pour chaque ligne : sélection du/des lots FEFO (`stock_service.fefo_lots(product_id)`) non bloqués, réservation via `stock_service.reserve_batch` (transaction + FOR UPDATE). Si `available_qty < qty` → 409 `STOCK_INSUFFICIENT` (rollback des réservations déjà faites). Si lot bloqué rencontré → 409 `BATCH_BLOCKED`. Stocke `reserved_batch_id`/`reserved_qty` par ligne.
- `prepare_order(order_id)` → `RÉSERVÉE → EN_PRÉPARATION` (`prepared_at`).
- `mark_ready(order_id)` → `EN_PRÉPARATION → PRÊTE`.
- `ship_order(order_id)` → `PRÊTE → EXPÉDIÉE` (`shipped_at`).
- `cancel_order(order_id)` → depuis `BROUILLON`/`VALIDÉE`/`RÉSERVÉE` → annulée (soft ou statut dédié) ; si `RÉSERVÉE`, libère toutes les réservations (`RESERVATION_RELEASE`).
- Calculs : `compute_line_total(item)` = `qty × unit_price − line_discount` ; `compute_order_totals(order)` = `Σ lignes × (1 + tax_rate) − global_discount` (remise globale plafonnée au sous-total). Helpers `_line_subtotal`, `_order_subtotal`, `_order_tax`, `_order_total`.

### 4.3 Livraisons (BL)
- `create_delivery(order_id, data)` → `Delivery(BROUILLON)` + `DeliveryItem`. Gardes : commande `RÉSERVÉE`/`EN_PRÉPARATION`/`PRÊTE`/`EXPÉDIÉE` ; chaque `DeliveryItem.quantity` ≤ qté restant à livrer de la ligne (`order_item.quantity − Σ livré`) (422 `DELIVERY_EXCEEDS_ORDER`) ; `batch_id` doit être un lot réservé pour la ligne (sinon 409 `BATCH_NOT_RESERVED`) et non bloqué (409 `BATCH_BLOCKED`).
- `prepare_delivery(delivery_id)` → `BROUILLON → PREPARATION`.
- `ship_delivery(delivery_id)` / `mark_delivered(delivery_id)` → génère pour chaque `DeliveryItem` : (a) `StockMovement OUT` de produit fini via `stock_service.issue_out(batch_id, qty, movement_type=SALE, reference=BL)` (utilise `_apply_out_guarded` → 409 `INSUFFICIENT_STOCK` si concurrence), (b) `RESERVATION_RELEASE` du lot correspondant. Passe le BL en `EXPEDIEE`/`LIVREE`. Met à jour la commande : si toutes les lignes sont totalement livrées → `LIVREE` (statut commande), sinon reste `EXPÉDIÉE` avec **reliquat** visible (`remaining_qty` par ligne).
- `cancel_delivery(delivery_id)` → `BROUILLON/PREPARATION → ANNULEE` (libère les réservations consommées si déjà expédié, à concevoir prudemment — préférer l'annulation avant expédition).

### 4.4 Commandes partielles & reliquats
- Chaque `SalesOrderItem` expose `delivered_qty = Σ DeliveryItem.quantity`. `remaining_qty = quantity − delivered_qty`.
- Plusieurs BL possibles ; le dernier BL qui clôt la ligne passe la commande en `LIVREE`. Un reliquat reste livrable ultérieurement (nouveau BL) tant que `remaining_qty > 0` et que la commande n'est pas annulée.
- Report possible vers jalon 10 : la facture reprendra les BL (livraisons) comme base de facturation (principe « facturer la livraison »).

### 4.5 Codes erreur `AppError` (français)
`CUSTOMER_NOT_FOUND` (404), `DUPLICATE_CUSTOMER` (409), `CUSTOMER_HAS_ORDERS` (409), `ORDER_NOT_FOUND` (404), `ORDER_NOT_DRAFT` (409), `ORDER_NOT_VALIDATED` (409, transition illégale ex. réserver depuis BROUILLON), `ORDER_ALREADY_RESERVED` (409), `STOCK_INSUFFICIENT` (409), `BATCH_BLOCKED` (409, qualité), `BATCH_NOT_RESERVED` (409), `NOT_FINISHED_PRODUCT` (422), `DUPLICATE_ORDER_LINE` (422), `DELIVERY_NOT_FOUND` (404), `DELIVERY_EXCEEDS_ORDER` (422), `CREDIT_EXCEEDED` (409), `INVALID_TRANSITION` (409), `INVALID_QUANTITY` (422).

---

## 5. Intégration avec les autres jalons

- **Stock (jalon 04)** : réservation (`reserve_batch`, `reserved_qty`, `available_qty`) et sortie produit fini (`issue_out`/`_apply_out_guarded` avec `FOR UPDATE`). `material_available` révisé pour soustraire les réservations.
- **Qualité (jalon 08)** : `StockBatch.blocked` → `reserve_batch` et `create_delivery` refusent (409 `BATCH_BLOCKED`). Lot bloqué jamais expédiable.
- **Recettes (jalon 05)** : la vente ne porte que sur des `Product.is_finished=True`. La production (jalon 06) alimentera le stock des produits finis vendus ici ; les lots de produits finis suivent le même `StockBatch`/FEFO.
- **Facturation (jalon 10, préparation)** : `Delivery` et `SalesOrder` exposent tous les montants nécessaires ; le jalon 10 générera une `Invoice` depuis une/plusieurs livraisons (`invoice_from_delivery`) en reprenant `DeliveryItem` → `InvoiceItem`. Aucune facture ici.

---

## 6. API (`/api/v1/sales`) & RBAC

Permissions à déclarer dans `permissions.py` : `customer.*` (read/create/update/delete), `sales.*` (read/create/update/validate/reserve/prepare/ship), `delivery.*` (read/create/prepare/ship). Routes (blueprint `sales`):

| Méthode & chemin | Action | Permission / Rôle |
|---|---|---|
| GET `/customers?search=&city=&status=&is_active=` | liste clients | `customer.read` |
| POST `/customers` | créer client | `customer.create` |
| GET `/customers/<id>` | détail | `customer.read` |
| PUT `/customers/<id>` | màj | `customer.update` |
| DELETE `/customers/<id>` | soft-delete | `customer.delete` |
| POST `/customers/<id>/reactivate` | réactiver | `customer.update` |
| GET `/orders?status=&customer_id=&search=&date_from=&date_to=` | liste commandes | `sales.read` |
| POST `/orders` | créer (BROUILLON) | `sales.create` |
| GET `/orders/<id>` | détail (+ items + réservations + BL) | `sales.read` |
| PUT `/orders/<id>` | màj (BROUILLON) | `sales.update` |
| POST `/orders/<id>/validate` | VALIDÉE | `sales.validate` |
| POST `/orders/<id>/reserve` | RÉSERVÉE (réserve stock) | `sales.reserve` |
| POST `/orders/<id>/prepare` | EN_PRÉPARATION | `sales.prepare` |
| POST `/orders/<id>/ready` | PRÊTE | `sales.prepare` |
| POST `/orders/<id>/ship` | EXPÉDIÉE | `sales.ship` |
| POST `/orders/<id>/cancel` | annuler + libérer réserv. | `sales.update` |
| GET `/orders/<id>/deliveries` | BL de la commande | `delivery.read` |
| POST `/orders/<id>/deliveries` | créer BL | `delivery.create` |
| GET `/deliveries?status=&customer_id=&order_id=` | liste BL | `delivery.read` |
| GET `/deliveries/<id>` | détail BL (+ items lots) | `delivery.read` |
| POST `/deliveries/<id>/prepare` | PREPARATION | `delivery.prepare` |
| POST `/deliveries/<id>/ship` | EXPEDIEE/LIVREE + sortie stock | `delivery.ship` |
| POST `/deliveries/<id>/cancel` | annuler | `delivery.update` |

**RBAC (rôles)** : `ADMIN` (tout), `COMMERCIAL` (crée commandes/clients, validate, reserve), `MAGASINIER` (prepare/ship commandes + deliveries, lecture stock), `RESPONSABLE_PRODUCTION` (lecture commandes/livraisons pour planifier production), `DIRECTEUR` (`READ_ALL` + validate). Les transitions d'état sensibles (`reserve`, `ship`) sont gardées côté service + permission, jamais seulement frontend.

**Codes statut HTTP** : 201 création, 200 lecture/action, 404 `*_NOT_FOUND`, 409 conflits (`STOCK_INSUFFICIENT`, `BATCH_BLOCKED`, `ORDER_NOT_VALIDATED`, `CREDIT_EXCEEDED`, `CUSTOMER_HAS_ORDERS`), 422 validation (`DUPLICATE_ORDER_LINE`, `DELIVERY_EXCEEDS_ORDER`, `NOT_FINISHED_PRODUCT`, `INVALID_QUANTITY`), 403 RBAC. Réponse homogène `{success, data}` / `{success, error:{code,message,details}}`.

---

## 7. Tests (pytest)

- `tests/test_sales_models.py` : contraintes CHECK (`quantity > 0`, `unit_price >= 0`, `line_discount >= 0`, `tax_rate >= 0`), unicité `(order_id, product_id)`, génération références `VTE-`/`BL-`, soft-delete client (RESTRICT sur commandes).
- `tests/test_sales_service.py` :
  - Création commande : copie prix vente, refus produit non fini (422), refus crédit dépassé (409 `CREDIT_EXCEEDED`).
  - Cycle de vie : `BROUILLON→VALIDÉE→RÉSERVÉE→EN_PRÉPARATION→PRÊTE→EXPÉDIÉE→LIVRÉE` ; transition illégale (`reserve` depuis BROUILLON) → 409 `ORDER_NOT_VALIDATED`.
  - Réservation : `reserve_order` crée mouvements `RESERVATION`, `available_qty` baisse ; stock insuffisant → 409 `STOCK_INSUFFICIENT` (rollback).
  - Lot bloqué qualité : `reserve_order`/`create_delivery` → 409 `BATCH_BLOCKED`.
  - Livraison → sortie stock : `mark_delivered` insère `StockMovement OUT` SALE + `RESERVATION_RELEASE` ; `batch_qty` baisse, réservation nulle.
  - Commandes partielles / reliquats : 2 BL successifs, `remaining_qty` correct, commande `LIVREE` au dernier BL.
  - Annulation commande `RÉSERVÉE` → libération réservations (pas de stock négatif).
- `tests/test_sales_api.py` : CRUD clients, cycle commande via endpoints, RBAC (commercial crée, magasinier prépare/expédie, 403 sur rôle non autorisé), 409/422 conformes, création BL partiel.
- `tests/test_seed.py` : clients + commandes démo créés.

---

## 8. Sécurité

- **RBAC backend** : chaque endpoint guardé par permission ; jamais de confiance au frontend.
- **Transactions** : réservation et livraison dans une seule transaction avec `SELECT ... FOR UPDATE` sur les lots (`_lock_batch`) → anti double-réservation / anti stock-négatif en concurrence.
- **Soft-delete** : clients/commandes/BL logiquement supprimés (`is_active`), `deactivated_at`, audit.
- **Audit** : `audit()` sur création/maj/suppression/réservation/livraison (traçabilité juridique des BL et lots).
- **Qualité** : enforcement lot bloqué (jalon 08) — refus réservation/expédition, empêchant la vente de lots non conformes.
- **Intégrité** : FK `RESTRICT` empêche la suppression d'un client/commande/lot référencé ; `unit_price` figé à la commande (pas de rétro-modif du prix produit).
- **Validation entrée** : marshmallow (longueurs, formats email, montants ≥ 0, quantités > 0).

---

## 9. Seed de démonstration

Dans `seed_service.py`, ajouter `_seed_sales()` (idempotent, exécution après jalons 2/4/5) :
- 4 clients démo : « Boulangerie Centrale » (grossiste), « Hôtel Le Royal » (hôtel), « Restaurant Saveurs » (restaurant), « Supermarché Nord » (supermarché), avec `credit_limit` et `payment_terms` variés.
- 2 commandes démo sur produits finis existants (`P-PAIN-001`, `P-VIEN-001`) : une commande `RÉSERVÉE` avec réservation de lots FEFO, une commande `BROUILLON`.

---

## 10. Documentation & critères d'acceptation

- Section « Ventes (Clients / Commandes / Livraison) (jalon 09) » ajoutée dans `docs/ARCHITECTURE.md`.
- Critères d'acceptation : client CRUD + soft-delete gardé ; cycle commande complet ; réservation impacte réellement `available_qty` ; livraison produit une vraie sortie `StockMovement OUT` (stock physique baissé) et libère la réservation ; lot bloqué qualité refusé (409) ; RBAC appliqué ; reliquats/commandes partielles corrects ; suite pytest verte.
