# Plan — Jalon 10 : Facturation

Date : 2026-08-13
Branche : `feature/erp-mvp`

## Objectif

Implémenter le module de facturation complet : factures client (depuis commandes/livraisons du jalon 09) et fournisseur (depuis réceptions/commandes du jalon 03), avoirs, paiements partiels/multiples, échéances, détection des retards et suivi des créances — avec hooks comptables prêts pour le jalon 11, dans le respect de la pile Flask 3 / SQLAlchemy 2 / marshmallow / JWT-RBAC.

## Tâches TDD

1. **Modèles + migration**
   - `app/models/billing.py` : `InvoiceStatus`, `InvoiceType`, `PaymentMethodType` (enums), `Invoice` (`FAC-`/`FACF-`), `InvoiceItem`, `CreditNote` (`AVO-`), `Payment` (`PAI-`), `PaymentMethod`.
   - Champs, FK `ondelete=RESTRICT`/`CASCADE`, index, soft-delete (`is_active`/`cancelled_*`), `TimestampMixin`, `recompute()`/`amount_due()`.
   - Migration Alembic (tête) + `to_dict()` par modèle.

2. **Permissions & RBAC**
   - Confirmer `invoice.read`/`invoice.create`/`invoice.issue`, `payment.read`/`payment.create` (déjà présents).
   - Ajouter `credit_note.read`, `credit_note.create` dans `app/permissions/permissions.py`.
   - RBAC : `COMPTABLE` émet (déjà `invoice.issue`/`payment.create`), `RESPONSABLE_PRODUCTION` lecture seule, `OPERATEUR` 403, client lit la sienne.

3. **Schémas** (`app/schemas/billing.py`)
   - `InvoiceCreateSchema`, `InvoiceItemSchema`, `InvoiceIssueSchema`, `PaymentCreateSchema`, `CreditNoteCreateSchema`, `PaymentMethodSchema` + schémas de lecture/sortie.

4. **Service** (`app/services/billing_service.py`)
   - `create_invoice_from_order` / `from_delivery` / `create_supplier_invoice`, `issue_invoice`, `record_payment`, `create_credit_note`, `cancel_invoice`, `list_overdue`, `get_*_balance`.
   - Gardes `AppError` (§4.1 spec), hooks `on_invoice_issued`/`on_payment_recorded`/`on_credit_note`/`on_invoice_cancelled` (stubs `billing_hooks.py` pour jalon 11).

5. **Routes + enregistrement** (`app/routes/billing.py`)
   - `/billing/invoices` (+ `/<id>/issue`, `/<id>/pay`, `/<id>/cancel`), `/billing/credit-notes`, `/billing/payments`, `/billing/methods`, `/billing/overdue` ; RBAC + swagger (flasgger) ; enregistrement du blueprint.

6. **Tâche périodique retard**
   - Celery : `check_overdue_invoices` (quotidien) appelant `billing_service.list_overdue` (idempotent).

7. **Seed** (`seed_service.py`)
   - `_seed_billing()` idempotent : méthodes de paiement + factures démo client/fournisseur + paiement partiel + avoir + facture en retard.

8. **Tests** (`tests/test_billing_*.py`)
   - Modèles (contraintes, `recompute`, `amount_due`), service (génération depuis commande/livraison/réception, paiement partiel, avoir plafonné, retard, annulation gardée), API (CRUD + actions, codes 404/409/422, RBAC), hooks (stubs appelés), seed.

9. **Docs + hooks compta**
   - Section « Facturation & Paiements (jalon 10) » dans `docs/ARCHITECTURE.md`.
   - Documenter les points d'extension comptables (`billing_hooks.py`) consommés en jalon 11.

## Critères de succès

- Suite pytest verte (modèles + service + API + RBAC + hooks).
- Facture client générée depuis `SalesOrder`/`Delivery` et facture fournisseur depuis `GoodsReceipt`/`PurchaseOrder`, montants HT/TTC cohérents.
- Paiements partiels/multiples, avoirs (partiels/totaux plafonnés au dû), détection `EN_RETARD`, annulation gardée (refus si déjà payée).
- Hooks `on_invoice_issued` / `on_payment_recorded` / `on_credit_note` déclarés et invoqués, prêts pour la génération des écritures comptables du jalon 11.
