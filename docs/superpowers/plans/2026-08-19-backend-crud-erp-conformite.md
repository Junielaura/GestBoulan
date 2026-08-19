# Conformité CRUD ERP backend — Plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Corriger les écarts du backend GestBoulan avec les normes CRUD ERP du guide (audit, périodes fermées, gardes de workflow, bugs permissions/réactivation, versioning, verrous, transactions).

**Architecture:** Corrections ciblées dans les services/routes/schémas Flask existants, en TDD, sans changer les interfaces API existantes (sauf ajout d'endpoints).

**Tech Stack:** Flask 3, Flask-SQLAlchemy 3, marshmallow, PostgreSQL (tests sur compose port 5434), pytest 8.3.

## Global Constraints

- Tests : `TEST_DATABASE_URL=postgresql://gestboulan:gestboulan@localhost:5434/gestboulan_test python -m pytest <fichier> -q`
- Harnais de test : `backend/tests/conftest.py` réparé (tâche 1) — prérequis de tout TDD.
- Contrat d'erreur : `AppError` et sous-classes (`ConflictError` 409, `ValidationError` 422, `NotFoundError` 404).
- Audit : `audit(action, module, entity, entity_id, old_values, new_values)` depuis `app.utils.audit`, ne committe jamais en interne.
- Style : fonctions-modules dans `sales_service`/`billing_service` ; méthodes statiques renvoyant des tuples dans `accounting_service`.
- Messages d'erreur en français, cohérents avec le code existant.

---

## Tâche 1 : Réparer le harnais de test (conftest + DB par défaut)

**Fichiers :**
- Modify: `backend/tests/conftest.py`

- [ ] **Écrire le test** — `tests/test_health.py` (existant) doit passer.
- [ ] **Vérifier l'échec** — `AttributeError: module 'pytest' has no attribute 'config'`.
- [ ] **Implémenter** — remplacer `conftest.py` (voir code dans la discussion).
- [ ] **Vérifier le succès** — `1 passed`.
- [ ] **Commit** — `fix(test): réparer conftest pour pytest 8.3 + DB test postgres 5434`

## Tâche 2 : Permission `supplier.delete` manquante

**Fichiers :**
- Modify: `backend/app/permissions/permissions.py`
- Test: `backend/tests/test_crud_supplier.py`

- [ ] Test admin DELETE supplier → 200 (échoue : 403).
- [ ] Implémenter : `"supplier.delete"` dans `PERMISSION_DEFINITIONS` + rôle `MAGASINIER`.
- [ ] Vérifier : test passe + suite `test_crud_supplier.py` verte.
- [ ] Commit : `fix(rbac): ajouter permission supplier.delete (DELETE fournisseur fonctionnel)`

## Tâche 3 : Réactivation client — restaurer `is_active`

**Fichiers :**
- Modify: `backend/app/services/sales_service.py:112-118`
- Test: `backend/tests/test_crud_customer.py`

- [ ] Test : delete puis reactivate → `is_active is True`, `status == "actif"` (échoue : is_active False).
- [ ] Implémenter : `customer.reactivate()` + `customer.status = CustomerStatus.ACTIF`.
- [ ] Commit : `fix(sales): la réactivation client restaure is_active`

## Tâche 4 : Versioning optimiste mort (fournisseur + client)

**Fichiers :**
- Modify: `backend/app/schemas/purchasing.py`, `backend/app/schemas/sales.py`
- Test: `backend/tests/test_crud_supplier.py`, `backend/tests/test_crud_customer.py`

- [ ] Test existant supplier stale version (409) + nouveau test customer (échoue : 422/ignoré).
- [ ] Implémenter : `version = fields.Integer(required=False)` dans `SupplierUpdateSchema` et `CustomerUpdateSchema`.
- [ ] Commit : `fix(versioning): exposer version dans les schémas supplier/customer (409 STALE_VERSION effectif)`

## Tâche 5 : Machines à états non contournables

**Fichiers :**
- Modify: `backend/app/services/sales_service.py`, `backend/app/services/billing_service.py`
- Test: `backend/tests/test_sales_api.py`, `backend/tests/test_billing_api.py`

- [ ] Tests : PUT statut → 422 `STATUS_NOT_DIRECTLY_SETTABLE` (SO/delivery/invoice) ; cancel livraison terminée → 409.
- [ ] Implémenter : gardes `ORDER_NOT_EDITABLE`/`DELIVERY_NOT_EDITABLE`/`INVOICE_NOT_EDITABLE` + rejet du champ `status` via PUT + garde `cancel_delivery`.
- [ ] Commit : `fix(workflow): transitions d'état non contournables (PUT sans statut, garde cancel livraison)`

## Tâche 6 : Audit des ventes

**Fichiers :**
- Modify: `backend/app/services/sales_service.py`
- Test: `backend/tests/test_audit_sales.py` (nouveau)

- [ ] Test : opérations client/commande → modules `customers` et `sales-orders` dans `/audit`.
- [ ] Implémenter : appels `audit()` avant chaque commit des fonctions mutantes.
- [ ] Commit : `feat(audit): tracer toutes les opérations ventes (clients, commandes, livraisons)`

## Tâche 7 : Audit de la facturation

**Fichiers :**
- Modify: `backend/app/services/billing_service.py`
- Test: `backend/tests/test_audit_billing.py` (nouveau)

- [ ] Test : modules `invoices`, `payments`, `credit-notes` dans `/audit`.
- [ ] Implémenter : appels `audit()` dans create/update/issue/cancel invoice, record_payment, create_credit_note.
- [ ] Commit : `feat(audit): tracer factures, paiements et avoirs`

## Tâche 8 : Comptabilité — audit + périodes fermées + gardes + lecture

**Fichiers :**
- Modify: `backend/app/services/accounting_service.py`, `backend/app/routes/accounting.py`
- Test: `backend/tests/test_accounting_compliance.py` (nouveau)

- [ ] Tests : entrée en période fermée → 409 ; fermeture période avec écritures → 200 ; cancel écriture postée → 409 ; audit module `accounting` ; GET `/journal-entries`.
- [ ] Implémenter : audit sur toutes les méthodes mutantes ; gardes période/exercice fermés dans create/post ; gardes statut dans post/cancel ; `validate_period_closure` sans blocage des écritures ; `get_journal_entries` + route GET.
- [ ] Commit : `fix(accounting): périodes fermées bloquent les écritures, gardes post/cancel, audit, GET journal-entries`

## Tâche 9 : Contre-passation des écritures postées

**Fichiers :**
- Modify: `backend/app/models/accounting.py`, `backend/app/services/accounting_service.py`, `backend/app/routes/accounting.py`
- Create: `backend/migrations/versions/20260819_reversal_of_journal_entry.py`
- Test: `backend/tests/test_accounting_compliance.py`

- [ ] Test : POST `/reverse` sur écriture postée → 201 avec `reversal_of_id` ; double reverse → 409.
- [ ] Implémenter : colonne `reversal_of_id` (+ migration), `reverse_journal_entry`, route POST.
- [ ] Commit : `feat(accounting): contre-passation d'écritures postées (reversal_of_id)`

## Tâche 10 : Verrou advisory références ACH/REC

**Fichiers :**
- Modify: `backend/app/services/purchasing_service.py:319-325`
- Test: `backend/tests/test_purchasing_api.py`

- [ ] Test séquentialité des références (correctif préventif de course).
- [ ] Implémenter : `pg_advisory_xact_lock` (clés 56/57).
- [ ] Commit : `fix(purchasing): verrou advisory sur références ACH/REC (concurrence)`

## Tâche 11 : Transactions atomiques commande / livraison / facture

**Fichiers :**
- Modify: `backend/app/services/sales_service.py:172-173`, `:357-358`, `backend/app/services/billing_service.py:90-91`
- Test: `backend/tests/test_sales_api.py`, `backend/tests/test_billing_api.py`

- [ ] Tests : erreur sur une ligne → aucun en-tête persisté (total 0).
- [ ] Implémenter : premier `commit()` → `flush()`, commit unique final.
- [ ] Commit : `fix(tx): création commande/livraison/facture atomique (flush + commit unique)`

## Tâche 12 : Endpoints paiements + factures fournisseurs

**Fichiers :**
- Modify: `backend/app/services/billing_service.py`, `backend/app/routes/billing.py`
- Test: `backend/tests/test_billing_api.py`

- [ ] Tests : GET `/billing/payments` → 200 ; POST `/billing/supplier-invoices` → 201 `fournisseur`.
- [ ] Implémenter : `list_payments`, route GET payments, route POST supplier-invoices.
- [ ] Commit : `feat(billing): endpoints paiements (liste) et factures fournisseurs`

---

## Vérification finale

- `cd backend && TEST_DATABASE_URL=postgresql://gestboulan:gestboulan@localhost:5434/gestboulan_test python -m pytest -q` → toute la suite passe.

## Hors périmètre (chantier frontend / suivi)
- Extension socle CRUD aux modules lecture seule ; validation frontend (Zod), tri/filtres, bug colonne statut, toasts, route guards lecture.
- Versioning optimiste des entités transactionnelles (commandes, factures…).
- `GoodsReceiptStatus` inutilisé, `DELIVERED` injoignable, rapprochement banque/caisse, workflow validation dépenses.
