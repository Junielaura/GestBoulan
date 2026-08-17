# Spec — Jalon 10 : Facturation

**Date :** 2026-08-13
**Statut :** Spécification à valider
**Dépend de :** jalon 09 (Ventes : `Customer`, `SalesOrder` [VTE-], `Delivery` [BL-], réservation/sortie de stock), jalon 03 (Achats : `Supplier`, `PurchaseOrder` [ACH-], `GoodsReceipt` [REC-] — base des factures fournisseur)
**Préparation pour :** jalon 11 (Comptabilité : génération des écritures depuis factures/paiements/avoirs), jalon 12 (Coûts & marges)

## 1. Objectif

Mettre en place le **module de facturation** complet de l'ERP :

- **Facturation client** : génération d'une facture `FAC-…` depuis une commande client (`SalesOrder`) ou une livraison (`Delivery` [BL-]), en tenant compte des lignes, quantités livrées et prix de vente.
- **Facturation fournisseur** : génération d'une facture `FACF-…` depuis une réception (`GoodsReceipt` [REC-]) ou une commande d'achat (`PurchaseOrder` [ACH-]).
- **Avoirs** : note de crédit `AVO-…` liée à une facture (totale ou partielle), avec motif et impact sur le montant dû.
- **Paiements** : enregistrement de règlements `PAI-…` (espèces, virement, carte, chèque…), **partiels ou multiples**, avec recalcul automatique du statut.
- **Échéances & créances** : dates d'échéance, détection des factures **en retard** (`EN_RETARD`), suivi de l'encours client/fournisseur.
- **Historique** : toute facture, paiement et avoir est audité ; cycle de vie des statuts tracé.

Le module respecte la pile imposée (Flask 3, Flask-SQLAlchemy 3 / SQLAlchemy 2, marshmallow, Flask-JWT-Extended + RBAC, Flask-Migrate/Alembic, flasgger) et les conventions transversales : couches routes → services → models, erreurs `AppError` → JSON `{success, error:{code, message, details}}`, soft-delete, audit, RBAC backend.

## 2. Portée

### 2.1 Inclus
- Modèles `Invoice`, `InvoiceItem`, `CreditNote`, `Payment`, `PaymentMethod` + enums `InvoiceStatus`, `InvoiceType`, `PaymentMethod`.
- Génération des factures client depuis `SalesOrder`/`Delivery` et fournisseur depuis `GoodsReceipt`/`PurchaseOrder`.
- Cycle de vie : `BROUILLON` → `ÉMISE` → `PARTIELLEMENT_PAYÉE` / `PAYÉE` (ou `EN_RETARD`) → `ANNULÉE`.
- Avoirs (notes de crédit) partiels ou totaux, liés à une facture.
- Paiements partiels/multiples, recalcul de statut, détection de retard (tâche périodique / cron Celery).
- API REST `/api/v1/billing/*` complète, RBAC, schémas marshmallow, swagger.
- **Hooks comptables** : points d'extension `on_invoice_issued` / `on_payment_recorded` / `on_credit_note` qui seront implémentés en jalon 11 pour générer les écritures (le hook est déclaré ici, le corps en 11).
- Tests pytest (génération, paiement partiel, avoir, retard, RBAC) et seed de factures démo.

### 2.2 Exclu (jalons ultérieurs)
- **Écritures comptables effectives** → jalon 11 (le hook est prêt, le générateur d'écritures est hors périmètre ici).
- **Plan comptable** (comptes, journaux) → jalon 11.
- Lettrage automatique, rapprochement bancaire → jalon 11/ultérieur.
- Relances automatiques par e-mail → ultérieur (la liste des factures en retard est fournie, l'envoi découplé).
- Déclarations de TVA / fiscalité → ultérieur.

## 3. Modèle de données (`app/models/billing.py`)

### 3.1 Enums

```python
class InvoiceStatus(PyEnum):
    BROUILLON = "brouillon"          # éditable, non comptabilisée
    EMISE = "emise"                  # envoyée au client/fournisseur, exigible
    PARTIELLEMENT_PAYEE = "partiellement_payee"
    PAYEE = "payee"
    EN_RETARD = "en_retard"          # échéance dépassée et solde > 0
    ANNULEE = "annulee"              # soft-delete logique (garde : pas de paiement)

class InvoiceType(PyEnum):
    CLIENT = "client"                # FAC-…, lien customer / order / delivery
    FOURNISSEUR = "fournisseur"      # FACF-…, lien supplier / po / receipt

class PaymentMethodType(PyEnum):
    VIREMENT = "virement"
    ESPECES = "especes"
    CARTE = "carte"
    CHEQUE = "cheque"
    PRELEVEMENT = "prelevement"
    AUTRE = "autre"
```

### 3.2 `Invoice`

| Champ | Type | Contrainte |
|---|---|---|
| `id` | Integer PK | |
| `reference` | String(30) unique, index | `FAC-YYYYMMDD-XXXX` (client) / `FACF-YYYYMMDD-XXXX` (fournisseur) |
| `type` | Enum `InvoiceType` | nullable=False |
| `status` | Enum `InvoiceStatus` | défaut `BROUILLON`, index |
| `customer_id` | FK `customers.id` ondelete=RESTRICT | nullable (type CLIENT) |
| `supplier_id` | FK `suppliers.id` ondelete=RESTRICT | nullable (type FOURNISSEUR) |
| `order_id` | FK `sales_orders.id` ondelete=RESTRICT | nullable (origine vente) |
| `delivery_id` | FK `deliveries.id` ondelete=RESTRICT | nullable (origine BL) |
| `purchase_order_id` | FK `purchase_orders.id` ondelete=RESTRICT | nullable (origine achat) |
| `goods_receipt_id` | FK `goods_receipts.id` ondelete=RESTRICT | nullable (origine réception) |
| `issue_date` | DateTime tz | date d'émission (set à l'émission) |
| `due_date` | DateTime tz | date d'échéance (calculée : issue_date + échéance en jours) |
| `payment_terms_days` | Integer | défaut 30 |
| `subtotal_ht` | Numeric(12,2) | somme lignes HT, >= 0 |
| `discount_amount` | Numeric(12,2) | remise globale, >= 0 |
| `tax_amount` | Numeric(12,2) | somme taxes, >= 0 |
| `total_ttc` | Numeric(12,2) | montant TTC dû à l'émission |
| `amount_paid` | Numeric(12,2) | cumul des paiements, >= 0 |
| `currency` | String(3) | défaut `EUR` |
| `notes` | Text | nullable |
| `is_active` | Boolean | défaut True (soft-delete) |
| `cancelled_at` / `cancelled_reason` | DateTime / String | si `ANNULEE` |
| `created_at` / `updated_at` | TimestampMixin | |

Relations : `items` (cascade delete-orphan), `payments`, `credit_notes`.
`amount_due()` → `total_ttc - amount_paid - SUM(credit_notes.amount)` (avoirs appliqués).
Index : `ix_invoices_status`, `ix_invoices_customer`, `ix_invoices_supplier`, `ix_invoices_due`.
Soft-delete : `is_active=False` + `status=ANNULEE` (annulation gardée par `cancel_invoice`).

### 3.3 `InvoiceItem`

| Champ | Type | Contrainte |
|---|---|---|
| `id` | Integer PK | |
| `invoice_id` | FK `invoices.id` ondelete=CASCADE | index |
| `description` | String(255) | libellé libre (sinon libellé produit) |
| `product_id` | FK `products.id` ondelete=RESTRICT | nullable (matière/produit facturé) |
| `quantity` | Numeric(12,3) | > 0 |
| `unit_price` | Numeric(12,2) | prix unitaire HT, >= 0 |
| `discount_pct` | Numeric(5,2) | remise ligne %, défaut 0 |
| `tax_rate` | Numeric(5,2) | taux de taxe %, défaut 20 (TVA FR) |
| `line_ht` | Numeric(12,2) | `quantity * unit_price * (1 - discount_pct/100)` |
| `line_tax` | Numeric(12,2) | `line_ht * tax_rate/100` |
| `line_ttc` | Numeric(12,2) | `line_ht + line_tax` |

L'entête `Invoice` recalcule `subtotal_ht`, `tax_amount`, `total_ttc` depuis ses lignes (méthode `recompute()`).

### 3.4 `CreditNote` (avoir)

| Champ | Type | Contrainte |
|---|---|---|
| `id` | Integer PK | |
| `reference` | String(30) unique, index | `AVO-YYYYMMDD-XXXX` |
| `invoice_id` | FK `invoices.id` ondelete=RESTRICT | facture source (nullable pour avoir hors facture) |
| `type` | Enum `InvoiceType` | hérité de la facture |
| `reason` | String(255) | motif (retour, erreur, geste commercial) |
| `amount` | Numeric(12,2) | montant TTC de l'avoir, > 0 |
| `status` | Enum `InvoiceStatus` (simplifié) | `BROUILLON`/`ÉMISE`/`ANNULEE` |
| `issued_at` | DateTime tz | |
| `is_active` / `cancelled_at` | Boolean / DateTime | soft-delete |
| `created_at` / `updated_at` | TimestampMixin | |

Relation : `invoice`. Un avoir ne peut dépasser le montant dû de la facture (`credit_amount ≤ invoice.amount_due()` à l'émission).

### 3.5 `Payment`

| Champ | Type | Contrainte |
|---|---|---|
| `id` | Integer PK | |
| `reference` | String(30) unique, index | `PAI-YYYYMMDD-XXXX` |
| `invoice_id` | FK `invoices.id` ondelete=CASCADE | index |
| `method_id` | FK `payment_methods.id` ondelete=RESTRICT | nullable (sinon `method_type` libre) |
| `method_type` | Enum `PaymentMethodType` | défaut `VIREMENT` |
| `amount` | Numeric(12,2) | > 0 |
| `payment_date` | DateTime tz | défaut now |
| `status` | Enum | `ENREGISTRE` / `VALIDE` / `ANNULE` |
| `reference_external` | String(100) | nullable (n° chèque, n° virement) |
| `is_active` / `cancelled_at` | Boolean / DateTime | soft-delete |
| `created_at` / `updated_at` | TimestampMixin | |

Relation : `invoice`. Le cumul `invoice.amount_paid` est recalculé à chaque paiement (dans une transaction).

### 3.6 `PaymentMethod` (table config)

| Champ | Type | Contrainte |
|---|---|---|
| `id` | Integer PK | |
| `code` | String(20) unique | ex `virement`, `especes` |
| `label` | String(80) | ex `Virement bancaire` |
| `type` | Enum `PaymentMethodType` | |
| `is_active` | Boolean | défaut True |

Seed (idempotent) : `virement`, `especes`, `carte`, `cheque`, `prelevement`.

### 3.7 Conventions transversales
- Tous les modèles héritent de `TimestampMixin` ; soft-delete via `is_active` / `deactivated_at` + `status=ANNULEE` pour les factures/avoirs.
- Chaque opération critique appelle `audit(action, "billing", "Invoice"/"Payment"/"CreditNote", id, ...)`.
- Références générées par `_next_reference(prefix)` (`FAC-`/`FACF-`/`AVO-`/`PAI-` + date + séquence incrémentale, cohérent avec `ACH-`/`REC-` du jalon 03).
- FK `ondelete=RESTRICT` sur les entités métier sources (pas de suppression d'une commande/livraison/réception déjà facturée).

## 4. Couche service (`app/services/billing_service.py`)

Fonctions transactionnelles (SQLAlchemy 2 `with db.session.begin()`), erreurs `AppError` en français, `audit()` sur chaque opération. Déclenchement des hooks comptables (§5).

- `create_invoice_from_order(order_id, items=None)` → `Invoice(type=CLIENT)`. Vérifie `SalesOrder` existante et `is_active`. Génère les lignes depuis `SalesOrder.items` (produit, qty, prix de vente) sauf si `items` fourni. Calcule `subtotal_ht`/`tax_amount`/`total_ttc`. Statut `BROUILLON`. `audit create`.
- `create_invoice_from_delivery(delivery_id)` → `Invoice(type=CLIENT)`. Source `Delivery` [BL-] : quantités livrées (les lignes déjà sorties de stock au jalon 09). `delivery_id` renseigné. `BROUILLON`.
- `create_supplier_invoice(po_id=None, receipt_id=None, ...)` → `Invoice(type=FOURNISSEUR)`. Depuis `GoodsReceipt` (quantités reçues, prix d'achat matière) ou `PurchaseOrder`. `supplier_id`, `purchase_order_id`/`goods_receipt_id` renseignés. `BROUILLON`.
- `issue_invoice(invoice_id)` → `BROUILLON`→`ÉMISE`. Gardes : 404 `INVOICE_NOT_FOUND`, 409 `INVOICE_NOT_DRAFT` (déjà émise), 409 `INVOICE_NO_ITEMS` (aucune ligne), 422 `INVOICE_INVALID_AMOUNT` (total <= 0). Set `issue_date=now`, `due_date=issue_date + payment_terms_days`. Si `due_date < now` → `EN_RETARD` direct. Déclenche `on_invoice_issued(invoice)` (hook jalon 11).
- `record_payment(invoice_id, amount, method_type, payment_date=None, reference_external=None)` → crée `Payment` (statut `ENREGISTRE`). Gardes : 404 `INVOICE_NOT_FOUND`, 409 `INVOICE_ALREADY_PAID` (si `amount_due()<=0`), 422 `PAYMENT_EXCEEDS_DUE` (montant > `amount_due()` + tolérance), 422 `INVALID_PAYMENT_AMOUNT` (<= 0). Recalcule `invoice.amount_paid` ; statut → `PAYÉE` si solde ≈ 0, sinon `PARTIELLEMENT_PAYEE`. Déclenche `on_payment_recorded(payment)` (hook jalon 11).
- `create_credit_note(invoice_id, amount, reason, items=None)` → `CreditNote`. Gardes : 404 `INVOICE_NOT_FOUND`, 409 `INVOICE_CANCELLED` (facture annulée), 422 `CREDIT_EXCEEDS_DUE` (montant > `amount_due()`). Diminue le montant dû (l'avoir est soustrait du solde). Statut `ÉMISE`. Déclenche `on_credit_note(note)` (hook jalon 11).
- `cancel_invoice(invoice_id, reason)` → `ÉMISE`/`PARTIELLEMENT_PAYÉE`→`ANNULEE`. Gardes : 409 `INVOICE_ALREADY_PAID` (refus si `amount_paid>0` — un avoir doit être émis plutôt), 409 `INVOICE_CANNOT_CANCEL` (déjà `ANNULEE`/`PAYÉE`). Soft-delete (`is_active=False`), `cancelled_at/reason`. Révoque les écritures en attente via hook (`on_invoice_cancelled`).
- `list_overdue(as_of=None)` → requête `status in (ÉMISE, PARTIELLEMENT_PAYÉE) AND due_date < as_of AND amount_due()>0`, bascule leur statut en `EN_RETARD` (tâche Celery `check_overdue_invoices` planifiée quotidiennement ; idempotente). Retourne la liste des factures en retard (créances).
- `get_invoice(invoice_id)` / `list_invoices(filters)` → pagination, filtres `status`, `type`, `customer_id`, `supplier_id`, `search` (référence).
- `get_customer_balance(customer_id)` / `get_supplier_balance(supplier_id)` → encours (somme `amount_due()` des factures non payées/annulées).

### 4.1 Codes erreur `AppError` (français)

| Code | HTTP | Sens |
|---|---|---|
| `INVOICE_NOT_FOUND` | 404 | Facture introuvable |
| `INVOICE_NOT_DRAFT` | 409 | Facture non à l'état brouillon |
| `INVOICE_NO_ITEMS` | 409 | Facture sans ligne |
| `INVOICE_INVALID_AMOUNT` | 422 | Montant total ≤ 0 |
| `INVOICE_ALREADY_PAID` | 409 | Facture déjà soldée |
| `INVOICE_CANCELLED` | 409 | Facture annulée |
| `INVOICE_CANNOT_CANCEL` | 409 | Annulation impossible (statut) |
| `PAYMENT_EXCEEDS_DUE` | 422 | Paiement > montant dû |
| `INVALID_PAYMENT_AMOUNT` | 422 | Montant ≤ 0 |
| `CREDIT_EXCEEDS_DUE` | 422 | Avoir > montant dû |
| `CREDIT_NOTE_NOT_FOUND` | 404 | Avoir introuvable |
| `PAYMENT_NOT_FOUND` | 404 | Paiement introuvable |
| `SUPPLIER_INVOICE_NO_SOURCE` | 422 | Facture fournisseur sans commande/réception |

## 5. Intégration & préparation comptabilité (jalon 11)

- **Ventes (jalon 09)** : `create_invoice_from_order` / `from_delivery` consomment `SalesOrder`/`Delivery`. Une facture est rattachée au `Delivery` [BL-] pour garantir la cohérence avec la sortie de stock réalisée en 09.
- **Achats (jalon 03)** : `create_supplier_invoice` consomme `GoodsReceipt` [REC-] / `PurchaseOrder` [ACH-].
- **Stock / Qualité** : un lot `blocked` (jalon qualité) **ne doit pas être facturable** tant que non libéré — garde à noter : `create_invoice_from_delivery` vérifie que les lignes livrées ne proviennent pas de lots bloqués (à implémenter dès que le jalon qualité expose le marqueur ; dette signalée, à coupler avec `quality.block`).
- **Comptabilité (jalon 11)** : hooks déclarés dans `billing_service` mais implémentés en 11 :
  - `on_invoice_issued(invoice)` → générera l'écriture de facturation (client : débit compte client / crédit ventes+TVA ; fournisseur : débit achats+TVA / crédit compte fournisseur).
  - `on_payment_recorded(payment)` → générera l'écriture de règlement (débit banque / crédit compte tiers).
  - `on_credit_note(note)` → générera l'écriture d'avoir (à l'envers de la facture).
  - `on_invoice_cancelled(invoice)` → annulera/contre-passera les écritures émises.
  Implémentation 11 : les hooks appellent `accounting_service.create_entries_from_invoice(...)`. Ici, les hooks sont des stubs importables (`billing_hooks.py`) pour ne pas créer de dépendance circulaire.

## 6. API (`/api/v1/billing`) & RBAC

Permissions cibles (à ajouter/confirmer dans `app/permissions/permissions.py`) : `invoice.read`, `invoice.create`, `invoice.issue` (déjà présents), `credit_note.read`, `credit_note.create`, `payment.read`, `payment.create` (déjà présents). RBAC :

| Méthode & chemin | Action | Permission |
|---|---|---|
| GET `/billing/invoices?status=&type=&customer_id=&supplier_id=&search=` | liste (pagination) | `invoice.read` |
| POST `/billing/invoices` | créer facture (payload `type`, `order_id`/`delivery_id` ou `po_id`/`receipt_id`) | `invoice.create` |
| GET `/billing/invoices/<id>` | détail + items + paiements + avoirs | `invoice.read` (client : sa facture uniquement) |
| POST `/billing/invoices/<id>/issue` | émettre (brouillon→émise) | `invoice.issue` |
| POST `/billing/invoices/<id>/pay` | enregistrer paiement `{amount, method_type, payment_date?, reference_external?}` | `payment.create` |
| POST `/billing/invoices/<id>/cancel` | annuler `{reason}` | `invoice.issue` |
| GET `/billing/credit-notes?invoice_id=&search=` | liste avoirs | `credit_note.read` |
| POST `/billing/credit-notes` | créer avoir `{invoice_id, amount, reason}` | `credit_note.create` |
| GET `/billing/payments?invoice_id=&search=` | liste paiements | `payment.read` |
| GET `/billing/methods` | méthodes de paiement | `invoice.read` |
| GET `/billing/overdue` | factures en retard (créances) | `invoice.read` (COMPTABLE/DIRECTEUR) |

Règles RBAC (cohérentes avec `ROLE_DEFAULT_PERMISSIONS`) :
- **COMPTABLE** : `invoice.*`, `credit_note.*`, `payment.*` (création + émission). C'est le rôle principal émetteur.
- **RESPONSABLE_PRODUCTION** : `invoice.read`, `payment.read` (suivi, pas d'émission) — à ajouter depuis la lecture `READ_ALL`.
- **COMMERCIAL** : `invoice.read` (déjà via `invoice.read`), ne peut émettre que si `invoice.issue` ajouté (à décider ; par défaut non).
- **CLIENT** (lecture restreinte) : un utilisateur lié à un `Customer` ne voit que ses propres factures (filtre `customer_id` imposé côté service, garde `INVOICE_FORBIDDEN` 403 sinon). À prévoir si un portail client existe (jalon 09/ultérieur).
- **DIRECTEUR** : `invoice.issue` (déjà), tout le reste via `READ_ALL`.

Réponses : `{success:true, data:{...}}` ; erreurs `{success:false, error:{code, message, details}}` avec les codes §4.1. Swagger (flasgger) documenté sur chaque route.

## 7. Tests (pytest)

- `tests/test_billing_models.py` : contraintes (quantité > 0, prix ≥ 0, montants ≥ 0), unicité des références `FAC-`/`FACF-`/`AVO-`/`PAI-`, soft-delete, recalcul `recompute()` de l'entête depuis les lignes, `amount_due()`.
- `tests/test_billing_service.py` :
  - `create_invoice_from_order` : facture client générée depuis `SalesOrder` avec lignes/HT/TTC corrects ; `from_delivery` depuis `Delivery`.
  - `create_supplier_invoice` : facture fournisseur depuis `GoodsReceipt`/`PurchaseOrder`.
  - `issue_invoice` : `BROUILLON`→`ÉMISE`, `due_date` calculée, garde `INVOICE_NOT_DRAFT` sur re-émission.
  - `record_payment` : paiement partiel → `PARTIELLEMENT_PAYÉE` ; paiement total → `PAYÉE` ; `PAYMENT_EXCEEDS_DUE` si trop perçu ; `INVALID_PAYMENT_AMOUNT` si ≤ 0.
  - `create_credit_note` : avoir partiel réduit le solde ; `CREDIT_EXCEEDS_DUE` si > dû ; `INVOICE_CANCELLED` refusé sur facture annulée.
  - `cancel_invoice` : `INVOICE_ALREADY_PAID` refusé si `amount_paid>0` ; `ANNULEE` posée en soft-delete.
  - `list_overdue` : bascule en `EN_RETARD` au-delà de `due_date` (date injectée).
- `tests/test_billing_api.py` : CRUD + `/issue`, `/pay`, `/cancel`, `/credit-notes`, `/overdue` ; codes statut (201/200/404/409/422) ; RBAC (COMPTABLE émet, RESPONSABLE_PRODUCTION lecture seule 403 sur émission, OPERATEUR 403).
- `tests/test_seed.py` : factures démo créées (voir §8).
- `tests/test_billing_hooks.py` : les hooks `on_invoice_issued`/`on_payment_recorded`/`on_credit_note` sont appelés (stub jalon 11 mocké) sans erreur.

## 8. Seed de démonstration

Dans `seed_service.py`, `_seed_billing()` (idempotent) :
- Méthodes de paiement : `virement`, `especes`, `carte`, `cheque`, `prelevement`.
- 2 factures client démo `FAC-…` depuis des `SalesOrder`/`Delivery` de démo (jalon 09), dont une `PARTIELLEMENT_PAYEE` (1 paiement partiel enregistré) et une `EN_RETARD` (échéance passée).
- 1 facture fournisseur démo `FACF-…` depuis une `GoodsReceipt` (jalon 03).
- 1 avoir `AVO-…` partiel sur une facture client.
- Paiements `PAI-…` associés.

## 9. Documentation
- Section « Facturation & Paiements (jalon 10) » dans `docs/ARCHITECTURE.md` (modèles, service, API, RBAC, hooks compta).
- Mention des hooks comptables prêts pour le jalon 11.

## 10. Critères d'acceptation
- Une facture client est générée depuis une commande/livraison avec montants HT/TTC cohérents.
- Une facture fournisseur est générée depuis une réception/commande d'achat.
- Paiements partiels et multiples gérés ; statut recalculé (`PARTIELLEMENT_PAYÉE`/`PAYÉE`).
- Avoirs partiels/totaux liés à une facture, plafonnés au montant dû.
- Détection des factures en retard (`EN_RETARD`) via tâche périodique.
- Annulation gardée (pas d'annulation d'une facture déjà payée).
- Les hooks `on_invoice_issued` / `on_payment_recorded` / `on_credit_note` sont déclarés et invoqués, prêts pour la génération des écritures en jalon 11.
- RBAC respecté ; suite pytest complète verte.
