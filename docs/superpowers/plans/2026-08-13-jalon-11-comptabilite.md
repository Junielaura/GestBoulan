# Plan — Jalon 11 : Comptabilité

Date : 2026-08-13
Branche : `feature/erp-mvp`

## Objectif

Mettre en place un véritable sous-système comptable intégré à l'ERP : plan comptable configurable, journaux configurables, écritures équilibrées (Σ débit = Σ crédit) avec immutabilité après validation, exercices et périodes comptables (ouvert/fermé) avec clôture, et génération automatique d'écritures depuis les modules transactionnels (facturation, achats, ventes, stock). Base de la trésorerie, des taxes/TVA, des dépenses, des centres de coûts et des rapports financiers du jalon 12.

Référence : `docs/superpowers/specs/2026-08-13-comptabilite-design.md`.

## Tâches TDD

1. **Modèles + migration** (✅ à cocher en fin de tâche)
   - `app/models/accounting.py` : `FiscalYear`, `AccountingPeriod`, `Account`, `Journal`, `JournalEntry`, `JournalEntryLine`, `Tax`, `TaxRate`, `CustomerAccount`, `SupplierAccount`, `BankAccount`, `CashRegister`, `Expense`, `ExpenseCategory`, `CostCenter` + enums (`AccountType`, `JournalType`, `EntryStatus`, `PeriodStatus`, `FiscalYearStatus`, `ThirdPartyType`).
   - Conventions : `TimestampMixin`, soft-delete (`is_active`/`deactivated_at`), `to_dict()`, index sur FK et filtres, contraintes CHECK (débit/crédit ≥ 0, un seul > 0), unicité `code`/`reference`.
   - Migration Alembic (tête) + enums natifs Postgres.

2. **Permissions**
   - `accounting.read`, `accounting.create`, `accounting.validate`, `accounting.close_period` (déjà déclarés). Vérifier `COMPTABLE` (création+validation+clôture+lecture) et `DIRECTEUR` (`accounting.validate`, `accounting.close_period`).

3. **Schémas** (`app/schemas/accounting.py`)
   - `AccountCreate/UpdateSchema`, `JournalCreateSchema`, `JournalEntryCreateSchema` (+ lignes imbriquées `JournalEntryLineSchema`), `FiscalYearCreateSchema`, `AccountingPeriodCreateSchema`, `TaxCreateSchema`/`TaxRateSchema`, `ExpenseCreateSchema`, `CostCenterCreateSchema`, `BankAccountCreateSchema`, `CashRegisterCreateSchema`.
   - Validation : débit/crédit exclusifs > 0, comptes/types valides, montants ≥ 0.

4. **Service** (`app/services/accounting_service.py`)
   - Plan comptable : `create_account`, `update_account`, `deactivate/reactivate_account`, `import_chart_of_accounts`, `list_accounts`.
   - Écritures : `create_entry` (vérif équilibre → 422 `ENTRY_UNBALANCED`), `post_entry` (vérif période ouverte/compte actif), `cancel_entry` (reprise OD), `_is_balanced`.
   - Hooks d'intégration : `on_invoice_issued` / `on_payment` (jalon 10), `on_goods_receipt` (jalon 03), `on_delivery` (jalon 09), `on_inventory_validated` (jalon 04), `create_expense_entry` — tous idempotents (`source`/`source_ref`).
   - Clôture : `close_period` (409 `PERIOD_CLOSED`), `close_year` (à nouveau, `FISCAL_YEAR_CLOSED`).
   - Consultation : `trial_balance`, `ledger`, `account_balance`.
   - Tous les codes d'erreur `AppError` FR (§4.6 de la spec).

5. **Routes + enregistrement** (`app/routes/accounting.py`)
   - `/fiscal-years`, `/fiscal-years/<id>/periods`, `/accounts` (+ `/import`, `/deactivate`, `/reactivate`), `/journals`, `/entries` (+ `/post`, `/cancel`), `/periods/<id>/close`, `/trial-balance`, `/ledger/<account_id>`, `/taxes` (+ `/rates`), `/expenses`, `/cost-centers`, `/bank-accounts`, `/cash-registers`.
   - Blueprint enregistré dans `app/__init__.py` ; RBAC sur chaque endpoint ; réponses `{success, data}` / erreurs `{success, error:{...}}`.

6. **Seed** (`seed_service.py` → `_seed_accounting()`)
   - Plan comptable de base FR configurable (extrait modifiable), journaux `ACH`/`VTE`/`BQ`/`CA`/`OD`, TVA 18 %, centres de coûts, exercice `2026` + 12 périodes mensuelles ouvertes. Idempotent (upsert par `code`).

7. **Tests** (pytest)
   - `test_accounting_models.py` : contraintes, unicité code, parent valide, soft-delete, arbre.
   - `test_accounting_service.py` : équilibre (422 `ENTRY_UNBALANCED`), `post` période fermée (409), compte inactif (422), génération depuis facture client/fournisseur, paiement, réception (jalon 03), inventaire (jalon 04), `close_period`/`close_year`, `trial_balance` (débit = crédit), `ledger` (solde courant), idempotence des hooks.
   - `test_accounting_api.py` : CRUD comptes/journaux/écritures, `/post`, `/trial-balance`, `/ledger`, RBAC (`COMPTABLE` ok, `OPERATEUR` 403 écriture), période fermée en API.
   - `test_seed_accounting.py` : seed idempotent.

8. **Docs**
   - Section « Comptabilité (jalon 11) » dans `docs/ARCHITECTURE.md` : modèles, service, API, RBAC, hooks d'intégration, seed.

## Critères de succès

- Suite pytest verte (modèles + service + API + seed comptables).
- Écritures générées **automatiquement** depuis la facturation (jalon 10), les achats/réceptions (jalon 03), le stock/inventaire (jalon 04), et les paiements.
- Plan comptable **configurable** (import + CRUD), non hardcodé.
- Écriture déséquilibrée refusée (422 `ENTRY_UNBALANCED`) ; immutabilité des écritures validées.
- Clôture de période fonctionnelle (verrouillage des saisies) ; clôture d'exercice (à nouveau).
- Balance et grand livre cohérents (Σ débit = Σ crédit).
- RBAC respecté (`COMPTABLE` complet, `OPERATEUR` lecture seule).
