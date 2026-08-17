# Spec — Jalon 11 : Comptabilité

**Date :** 2026-08-13
**Statut :** Spécification détaillée (module critique)
**Dépend de :** jalon 03 (achats / réception), jalon 04 (stock / inventaire → écritures), jalon 09 (ventes / livraison), jalon 10 (facturation : hooks `on_invoice_issued` / `on_payment` prêts à générer des écritures), jalon 01 (auth / RBAC : rôle `COMPTABLE` déjà défini)
**Préparation pour :** jalon 12 (frontend : tableaux de bord financiers, balance, grand livre, résultat)

Références métier (prompt maître) : §24 Module Comptabilité, §25 Plan comptable, §26 Journaux, §27 Écritures, §28 Périodes, §29 Trésorerie, §30 TVA/Taxes, §31 Centres de coûts, §32 Comptabilité analytique, §33 Rapports.

## 1. Objectif

Mettre en place un **véritable sous-système comptable intégré à l'ERP**, et non un simple tableau de revenus/dépenses. Le module doit fournir :

- un **plan comptable configurable** (comptes, types, classes, arbre de comptes) importable et non hardcodé ;
- des **journaux comptables configurables** (achats, ventes, banque, caisse, opérations diverses) ;
- la **saisie et la validation d'écritures équilibrées** (Σ débit = Σ crédit), avec immutabilité après validation ;
- la gestion des **exercices fiscaux** et des **périodes comptables** (ouvert / fermé) avec clôture ;
- la **génération automatique d'écritures** depuis les modules transactionnels (facturation, achats, ventes, stock) via les hooks du jalon 10 et des jalons 03/04/09 ;
- les bases de la **trésorerie** (comptes bancaires, caisses), des **taxes/TVA**, des **dépenses**, des **centres de coûts** et de la **comptabilité analytique** ;
- la production de la **balance** et du **grand livre** (base des rapports du jalon 12/33).

Le journal des écritures doit toujours respecter `TOTAL DÉBIT = TOTAL CRÉDIT`. Le backend refuse toute écriture déséquilibrée.

## 2. Portée

### 2.1 Inclus
- Modèles complets : `FiscalYear`, `AccountingPeriod`, `Account` (plan comptable), `Journal`, `JournalEntry`, `JournalEntryLine`, `Tax`, `TaxRate`, `CustomerAccount`, `SupplierAccount`, `BankAccount`, `CashRegister`, `Expense`, `ExpenseCategory`, `CostCenter`.
- Plan comptable **configurable** (import JSON/CSV ou CRUD) ; arbre de comptes par `parent_id` ; comptes « total » vs « feuille ».
- Journaux configurables avec séquences de numérotation.
- Saisie d'écritures en brouillard, validation (`post`), annulation par écriture de reprise/contra (pas de suppression d'une écriture validée).
- Génération automatique d'écritures via hooks depuis facturation (jalon 10), réception fournisseur (jalon 03), livraison/vente (jalon 09), inventaire (jalon 04).
- Périodes et exercices : ouverture, fermeture de période, clôture d'exercice (à nouveau).
- Balance et grand livre.
- Taxes/TVA configurables (moteur de taux à dates d'effet).
- Dépenses, catégories de dépenses, comptes bancaires, caisses, centres de coûts.
- API REST `/api/v1/accounting/*`, RBAC (`COMPTABLE` / `ADMINISTRATEUR` / `DIRECTEUR`), tests pytest, seed (plan de base FR configurable + journaux + période ouverte).

### 2.2 Exclu (jalons ultérieurs)
- États financiers réglementaires détaillés (bilan, compte de résultat formatés, liasse) → jalon 12/ultérieur (mais la balance et le grand livre en posent les bases).
- Déclarations fiscales/TVA périodiques pré-formatées (base posée via `Tax`/`TaxRate`).
- Comptabilité analytique complète (coût par produit/recette/atelier/centre, marges) → jalon 12 ; le modèle `CostCenter` et l'affectation par ligne la préparent.
- Rapprochement bancaire avancé, lettrage automatique → bases posées (voir §4 `lettering_key`), automatisation ultérieure.
- Multidevise → non couvert (devise unique `FCFA` par défaut, montants `Numeric`).

## 3. Modèle de données (`app/models/accounting.py`)

Conventions respectées : `TimestampMixin`, soft-delete (`is_active` / `deactivated_at`) sauf où l'immutabilité est métier (écritures), `audit()` sur opérations critiques, `to_dict()`.

### 3.1 Enums
```python
class AccountType(PyEnum):
    ASSET = "asset"          # Actif (classe 1-5 selon usage FR)
    LIABILITY = "liability"  # Passif
    EQUITY = "equity"        # Capitaux propres
    REVENUE = "revenue"      # Produits
    EXPENSE = "expense"      # Charges

class JournalType(PyEnum):
    PURCHASE = "purchase"    # Journal des achats
    SALES = "sales"          # Journal des ventes
    BANK = "bank"            # Journal de banque
    CASH = "cash"            # Journal de caisse
    OD = "od"                # Opérations diverses

class EntryStatus(PyEnum):
    DRAFT = "draft"          # Brouillard (modifiable)
    POSTED = "posted"        # Validé (immutable, hors annulation par reprise)
    CANCELLED = "cancelled"  # Annulé par écriture de reprise

class PeriodStatus(PyEnum):
    OPEN = "open"
    CLOSED = "closed"

class FiscalYearStatus(PyEnum):
    OPEN = "open"
    CLOSED = "closed"

class ThirdPartyType(PyEnum):
    NONE = "none"
    CUSTOMER = "customer"
    SUPPLIER = "supplier"
```

### 3.2 `FiscalYear`
- `id`, `code` (unique, ex `"2026"`), `label` (ex `"Exercice 2026"`), `start_date`, `end_date` (Date), `status` (enum, défaut `OPEN`), `is_active` (soft-delete), `deactivated_at`.
- `periods` : relation `AccountingPeriod` (cascade).
- Contrainte : `start_date < end_date` (422 `INVALID_FISCAL_YEAR`).

### 3.3 `AccountingPeriod`
- `id`, `fiscal_year_id` (FK fiscal_years), `code` (ex `"2026-01"`), `label` (ex `"Janvier 2026"`), `period_type` (String, défaut `"month"`), `start_date`, `end_date` (Date), `status` (enum, défaut `OPEN`), `closed_at` (DateTime nullable), `closed_by` (Int nullable, user id).
- Index : unique `(fiscal_year_id, code)` ; index `start_date`, `status`.
- Une période fermée n'accepte plus de validation d'écriture normale (`PERIOD_CLOSED`).

### 3.4 `Account` (plan comptable)
- `id`, `code` (String, unique, ex `"401100"`), `label`, `account_type` (enum), `account_class` (String, ex `"4"`, 1 caractère de la classe FR), `parent_id` (FK accounts, nullable, self-relation arbre), `is_detail` (Boolean, défaut `True` : compte feuille vs total), `is_active` (soft-delete), `deactivated_at`.
- Relations : `parent` (backref `children`), `lines` (écritures).
- Index : `code` (unique), `account_type`, `account_class`, `parent_id`, `is_active`.
- Contrainte : `code` unique → 409 `DUPLICATE_ACCOUNT_CODE` ; `parent_id` doit référencer un compte `is_detail=False` (422 `INVALID_ACCOUNT_PARENT`).

### 3.5 `Journal`
- `id`, `code` (String unique, ex `"ACH"`), `label`, `journal_type` (enum), `sequence_current` (Integer, défaut 0, compteur de numérotation), `is_active` (soft-delete), `deactivated_at`.
- `entries` : relation `JournalEntry`.
- Index : `code` unique.

### 3.6 `JournalEntry`
- `id`, `reference` (String unique, ex `"ECR-2026-01-0001"`), `journal_id` (FK journals), `period_id` (FK accounting_periods), `entry_date` (Date), `label`, `status` (enum, défaut `DRAFT`), `source` (String nullable : `sales`/`purchase`/`stock`/`invoice`/`payment`/`manual`/`expense`), `source_ref` (String nullable : id/ref de la pièce d'origine), `created_by` (Int), `posted_at` (DateTime nullable), `posted_by` (Int nullable), `is_active` (soft-delete, garde-fou), `deactivated_at`.
- `lines` : relation `JournalEntryLine` (cascade).
- Génération référence : `{YYYYMM}` de `entry_date` + séquence incrémentée par journal/période (`ECR-{period_code}-{seq:04d}`).
- Index : `reference` unique, `journal_id`, `period_id`, `status`, `entry_date`, `source`.

### 3.7 `JournalEntryLine`
- `id`, `entry_id` (FK journal_entries), `account_id` (FK accounts), `debit` (Numeric(14,2) ≥ 0), `credit` (Numeric(14,2) ≥ 0), `third_party_type` (enum, défaut `NONE`), `third_party_id` (Int nullable → customer_id ou supplier_id selon type), `reference` (String nullable : n° pièce), `cost_center_id` (FK cost_centers, nullable), `tax_id` (FK taxes, nullable), `label` (String nullable), `lettering_key` (String nullable : pour lettrage ultérieur).
- Contraintes (CHECK + service) : exactement un des deux `debit`/`credit` > 0 (l'autre = 0) ; jamais les deux nuls → 422 `INVALID_ENTRY_LINE`.
- Index : `entry_id`, `account_id`, `third_party_type`, `third_party_id`, `cost_center_id`, `lettering_key`.

### 3.8 `Tax` / `TaxRate`
- `Tax` : `id`, `code` (unique, ex `"TVA-NORMAL"`), `name`, `is_active`, `deactivated_at`. Relation `rates`.
- `TaxRate` : `id`, `tax_id` (FK taxes), `rate` (Numeric(5,2) ≥ 0, ex `18.00`), `date_start`, `date_end` (Date nullable), `is_active`, `account_id` (FK accounts : compte de taxe, ex `4457` collectée / `4456` déductible), `deactivated_at`.
- Index : `tax_id`, `date_start`, `is_active`.

### 3.9 `CustomerAccount` / `SupplierAccount`
- `CustomerAccount` : `id`, `customer_id` (FK customers, unique), `account_id` (FK accounts, ex `411000`), `deactivated_at`.
- `SupplierAccount` : `id`, `supplier_id` (FK suppliers, unique), `account_id` (FK accounts, ex `401000`), `deactivated_at`.
- Ces tables relient un tiers du référentiel au compte de tiers comptable (liaison des écritures automatiques).

### 3.10 `BankAccount` / `CashRegister`
- `BankAccount` : `id`, `label`, `iban` (String nullable), `account_id` (FK accounts, ex `512000`), `opening_balance` (Numeric), `is_active`, `deactivated_at`. Solde calculé depuis les écritures (pas stocké en dur).
- `CashRegister` : `id`, `label`, `account_id` (FK accounts, ex `530000`), `opening_balance` (Numeric), `is_active`, `deactivated_at`.

### 3.11 `Expense` / `ExpenseCategory`
- `ExpenseCategory` : `id`, `code` (unique), `label`, `account_id` (FK accounts : compte de charge par défaut), `is_active`, `deactivated_at`.
- `Expense` : `id`, `reference` (ex `"DEP-2026-0001"`), `date`, `expense_category_id` (FK), `amount` (Numeric > 0), `tax_id` (FK nullable), `supplier_id` (FK nullable), `account_id` (FK accounts : imputation charge), `cost_center_id` (FK nullable), `paid_from` (enum `bank`/`cash`/`none`), `bank_account_id` (FK nullable), `cash_register_id` (FK nullable), `journal_entry_id` (FK journal_entries nullable : écriture générée), `label`, `is_active`, `deactivated_at`.
- Index : `reference` unique, `expense_category_id`, `supplier_id`, `journal_entry_id`.

### 3.12 `CostCenter`
- `id`, `code` (unique), `label` (ex `"Production"`, `"Pâtisserie"`, `"Administration"`), `parent_id` (FK cost_centers nullable, arbre), `is_active`, `deactivated_at`.
- Index : `code` unique, `parent_id`.

### 3.13 Contraintes transverses / intégrité
- Écriture équilibrée : `SUM(debit) = SUM(credit)` sur les lignes d'une entrée. Vérifiée au niveau service (et testée) ; un `CHECK` agrégé n'étant pas portable, on documente l'invariant et on le garantit avant `post`.
- Soft-delete partout sauf sur `JournalEntry`/`JournalEntryLine` validées (immutabilité ; annulation = écriture contra).
- Toute écriture validée est immutable (pas de `PUT` après `POSTED`) ; corrections uniquement par écriture de reprise (`cancel_entry`).
- Index sur toutes les FK et colonnes de filtre fréquent (`status`, `entry_date`, `account_id`, `period_id`).

## 4. Couche service (`app/services/accounting_service.py`)

Toutes les fonctions sont transactionnelles (`db.session`), lèvent des `AppError` (codes/messages FR), et appellent `audit()` sur les opérations critiques.

### 4.1 Plan comptable & journaux
- `create_account(data)` / `update_account(account_id, data)` / `deactivate_account(account_id)` / `reactivate_account(account_id)` : unicité du `code` (409 `DUPLICATE_ACCOUNT_CODE`), parent valide, soft-delete.
- `import_chart_of_accounts(rows)` : import en masse (liste de dicts `code,label,type,class,parent_code?`), idempotent (upsert par `code`). Utilisé par le seed.
- `list_accounts(filters)` : filtres `type`, `account_class`, `parent_id`, `is_active`, `is_detail`.
- `create_journal(data)` / `list_journals()` : `code` unique ; `sequence_current` géré en interne.

### 4.2 Saisie & validation des écritures
- `create_entry(data)` : crée une écriture en `DRAFT`. Valide chaque ligne (`debit` xor `credit` > 0 → 422 `INVALID_ENTRY_LINE`), comptes actifs (sinon 422 `ACCOUNT_INACTIVE`), et **l'équilibre** (`Σ débit == Σ crédit` en `Decimal`). Déséquilibré → 422 `ENTRY_UNBALANCED`. Génère la `reference`. Audit.
- `_is_balanced(entry)` : helper `abs(total_debit - total_credit) < Decimal("0.01")`.
- `post_entry(entry_id, user_id)` :
  - refuse si `status != DRAFT` (409 `ENTRY_NOT_DRAFT` / `ENTRY_ALREADY_POSTED`) ;
  - refuse si `period.status == CLOSED` (409 `PERIOD_CLOSED`) ;
  - refuse si un compte de ligne est inactif (422 `ACCOUNT_INACTIVE`) ;
  - refuse si déséquilibré (422 `ENTRY_UNBALANCED`, garde-fou) ;
  - passe en `POSTED`, renseigne `posted_at`/`posted_by`. Audit.
- `cancel_entry(entry_id, user_id)` : crée une écriture de reprise (lignes inversées débit↔crédit) dans le journal OD, marque l'origine `CANCELLED`. Mécanisme contrôlé (pas de `DELETE`).

### 4.3 Hooks de génération automatique (intégration jalons 03/04/09/10)
Tous produisent une écriture `POSTED` (ou `DRAFT` selon paramètre) dans le journal approprié, avec `source`/`source_ref`, libellés explicites, et affectation des comptes de tiers via `CustomerAccount`/`SupplierAccount`.

- `on_invoice_issued(invoice)` (**jalon 10**) :
  - **Facture CLIENT** : `Dr Client (411)` / `Cr Ventes (70x)` / `Cr TVA collectée (4457)`. Le montant HT est crédité au compte de produit du type de vente ; la TVA via le `TaxRate` actif à la date.
  - **Facture FOURNISSEUR** : `Dr Achats/Stock (60x/32x)` / `Dr TVA déductible (4456)` / `Cr Fournisseur (401)`.
- `on_payment(payment)` (**jalon 10**) :
  - **Encaissement client** : `Dr Banque/Caisse (512/530)` / `Cr Client (411)`.
  - **Décaissement fournisseur** : `Dr Fournisseur (401)` / `Cr Banque/Caisse (512/530)`.
- `on_goods_receipt(receipt)` (**jalon 03**) : à la validation de la réception, génère `Dr Stock (32x)` / `Dr TVA déductible (4456)` / `Cr Fournisseur (401)` basé sur la valeur de la réception (engagement au réceptionnement, conforme au plan comptable configurable). Idempotent (une seule écriture par réception).
- `on_delivery(delivery)` (**jalon 09**) : la reconnaissance du produit est liée à la facture client (voir `on_invoice_issued`) ; pour les livraisons sans facture immédiate, génère une écriture de « vente en cours / client » via le journal des ventes.
- `on_inventory_validated(inventory)` (**jalon 04**) : à la validation de l'inventaire, génère l'écriture d'écarts : `Dr` ou `Cr Stock (32x)` selon variance,contrepartie `Cr`/`Dr Charge d'inventaire (603/71x)`. Base de la valorisation du stock.
- `create_expense_entry(expense)` : génère `Dr Charge (catégorie)` / `Dr TVA déductible` / `Cr Banque/Caisse` (ou `Cr Compte d'attente` si non payé).

### 4.4 Périodes & clôture
- `open_period(...)` / `close_period(period_id, user_id)` : passe la période en `CLOSED`, renseigne `closed_at`/`closed_by`. Après fermeture, `post_entry` lève 409 `PERIOD_CLOSED` (sauf écritures de reprise OD explicitement autorisées).
- `close_year(fiscal_year_id, user_id)` :
  - ferme toutes les périodes restantes ;
  - génère l'écriture de clôture (à nouveau) : solde des comptes de charges et de produits vers le compte de résultat (`12x`/`129`), reports des comptes de bilan. Immutabilité de l'exercice (`FISCAL_YEAR_CLOSED`).

### 4.5 Consultation
- `trial_balance(fiscal_year_id=None, period_id=None)` : pour chaque compte (feuille) utilisé, agrège `debit`, `credit`, `solde` (signé selon `account_type` : actif/dépense = débiteur, passif/capitaux/produit = créditeur). Retourne aussi totaux généraux (doivent être égaux).
- `ledger(account_id, fiscal_year_id=None, period_id=None)` : lignes de l'historique du compte, ordonnées par date/référence, avec **solde courant** (running balance) par ligne.
- `account_balance(account_id, period_id=None)` : solde signé (helper).

### 4.6 Codes d'erreur `AppError` (FR)
| Code | HTTP | Signification |
|---|---|---|
| `ENTRY_UNBALANCED` | 422 | Écriture non équilibrée (Σ débit ≠ Σ crédit) |
| `INVALID_ENTRY_LINE` | 422 | Une ligne doit avoir exactement un montant débit ou crédit > 0 |
| `ACCOUNT_INACTIVE` | 422 | Compte comptable inactif |
| `ACCOUNT_NOT_FOUND` | 404 | Compte introuvable |
| `DUPLICATE_ACCOUNT_CODE` | 409 | Code de compte déjà utilisé |
| `INVALID_ACCOUNT_PARENT` | 422 | Compte parent invalide |
| `ENTRY_NOT_DRAFT` | 409 | Écriture non modifiable hors brouillard |
| `ENTRY_ALREADY_POSTED` | 409 | Écriture déjà validée |
| `PERIOD_CLOSED` | 409 | Période comptable fermée |
| `PERIOD_NOT_FOUND` | 404 | Période introuvable |
| `FISCAL_YEAR_CLOSED` | 409 | Exercice déjà clôturé |
| `JOURNAL_NOT_FOUND` | 404 | Journal introuvable |
| `INVALID_FISCAL_YEAR` | 422 | Exercice invalide (dates) |

## 5. Intégration avec les autres modules

Le module comptable est le **réceptacle de toutes les opérations financières** des modules transactionnels :

- **Achats (jalon 03)** : `purchasing_service` appelle `accounting_service.on_goods_receipt` lors de la validation d'une réception → écriture stock/fournisseur.
- **Stock (jalon 04)** : `stock_service` appelle `accounting_service.on_inventory_validated` à la validation d'un inventaire → écriture d'écarts.
- **Ventes (jalon 09)** : `sales_service` déclenche la reconnaissance via la facture client (voir ci-dessous).
- **Facturation & paiements (jalon 10)** : hooks `on_invoice_issued` / `on_payment` (déjà câblés dans le jalon 10) → écritures client/fournisseur/banque/CAISSE.
- **Qualité (jalon 08)** : n'impacte pas directement la comptabilité ; à noter pour le suivi des écarts de lots (detta analytique jalon 12).
- Tous les hooks sont **idempotents** (une seule écriture par pièce d'origine, via `source`/`source_ref`) pour éviter les doublons en cas de retry.

## 6. API (`/api/v1/accounting`) & RBAC

Permissions déjà déclarées dans `app/permissions/permissions.py` : `accounting.read`, `accounting.create`, `accounting.validate`, `accounting.close_period`. Le rôle `COMPTABLE` possède déjà ces 4 permissions.

| Méthode & chemin | Action | Permission |
|---|---|---|
| GET `/fiscal-years` | Lister exercices | `accounting.read` |
| POST `/fiscal-years` | Créer exercice | `accounting.create` |
| GET `/fiscal-years/<id>/periods` | Périodes d'un exercice | `accounting.read` |
| POST `/fiscal-years/<id>/periods` | Créer période | `accounting.create` |
| GET `/accounts` | Plan comptable (filtres type/classe/parent/is_active) | `accounting.read` |
| POST `/accounts` | Créer un compte | `accounting.create` |
| POST `/accounts/import` | Import plan comptable | `accounting.create` |
| GET `/accounts/<id>` | Détail compte | `accounting.read` |
| PUT `/accounts/<id>` | Modifier compte | `accounting.create` |
| POST `/accounts/<id>/deactivate` | Désactiver compte | `accounting.create` |
| POST `/accounts/<id>/reactivate` | Réactiver compte | `accounting.create` |
| GET `/journals` | Lister journaux | `accounting.read` |
| POST `/journals` | Créer journal | `accounting.create` |
| GET `/entries` | Lister écritures (filtres journal/période/statut/date) | `accounting.read` |
| POST `/entries` | Créer écriture (brouillard) | `accounting.create` |
| GET `/entries/<id>` | Détail écriture + lignes | `accounting.read` |
| PUT `/entries/<id>` | Modifier écriture (si DRAFT) | `accounting.create` |
| POST `/entries/<id>/post` | Valider écriture | `accounting.validate` |
| POST `/entries/<id>/cancel` | Annuler (reprise) | `accounting.validate` |
| GET `/periods` | Lister périodes | `accounting.read` |
| POST `/periods/<id>/close` | Clôturer période | `accounting.close_period` |
| GET `/trial-balance?period_id=&fiscal_year_id=` | Balance | `accounting.read` |
| GET `/ledger/<account_id>?period_id=` | Grand livre d'un compte | `accounting.read` |
| GET/POST `/taxes`, `/taxes/<id>/rates` | Taxes/TVA | `accounting.read` / `accounting.create` |
| GET/POST `/expenses`, `/cost-centers`, `/bank-accounts`, `/cash-registers` | Trésorerie & dépenses | `accounting.read` / `accounting.create` |

Conventions : réponses `{success, data}` ; erreurs `{success, error:{code, message, details}}` ; pagination sur les listes (`page`, `per_page`) ; `COMPTABLE` = création + validation + clôture + lecture ; `OPERATEUR` = 403 en écriture ; `ADMINISTRATEUR`/`DIRECTEUR` = lecture + validation/clôture.

## 7. Tests (pytest)

- `tests/test_accounting_models.py` : contraintes (débit/crédit ≥ 0, exactement un > 0), unicité `code` compte (409), `parent_id` valide, `status` période, soft-delete, arbre de comptes.
- `tests/test_accounting_service.py` :
  - `create_entry` déséquilibrée → 422 `ENTRY_UNBALANCED` ; équilibrée → OK.
  - `post_entry` sur période fermée → 409 `PERIOD_CLOSED` ; compte inactif → 422 `ACCOUNT_INACTIVE` ; idempotence de `post`.
  - Génération depuis **facture client** (Dr Client / Cr Ventes / Cr TVA), **facture fournisseur** (Dr Stock / Dr TVA / Cr Fournisseur), **paiement** (Dr Banque / Cr Client), **réception fournisseur** (jalon 03), **inventaire** (jalon 04, écart +/-).
  - `close_period` empêche nouvelles écritures ; `close_year` génère à nouveau.
  - `trial_balance` : totaux débit = crédit ; `ledger` : solde courant correct et ordonné.
  - Libellés et `source`/`source_ref` renseignés ; idempotence des hooks (2 appels = 1 écriture).
- `tests/test_accounting_api.py` : CRUD comptes/journaux/écritures, `/post`, `/trial-balance`, `/ledger`, RBAC (`COMPTABLE` ok, `OPERATEUR` 403 en écriture, 200 en lecture), validation période fermée en API.
- `tests/test_seed_accounting.py` : plan de base + journaux + période ouverte créés (idempotent).

## 8. Sécurité & intégrité

- **Immutabilité** : une écriture `POSTED` n'est jamais modifiée ni supprimée ; seule une annulation par écriture de reprise (`cancel_entry`, journal OD) est permise. Audit de chaque reprise.
- **Période fermée** : verrouillage des saisies normales (422/409), correction uniquement par OD autorisé.
- **RBAC backend** : aucune autorisation côté frontend seulement ; vérification `accounting.*` sur chaque route.
- **Soft-delete** : comptes/journaux désactivables mais jamais purgés ; un compte inactif bloque les nouvelles écritures (`ACCOUNT_INACTIVE`) sans casser l'historique.
- **Transactions** : toutes les écritures et hooks dans une transaction SQL ; `SELECT ... FOR UPDATE` sur la période lors d'un `post` en concurrence (anti-double-validation).
- **Audit** : `audit()` sur création/validation/annulation/clôture (qui, quoi, quand, détails).
- **Équilibre garanti** : invariant Σ débit = Σ crédit vérifié avant `post` et testé en CI.
- **Numérotation** : références `ECR-...` uniques et monotones par période/journal.

## 9. Seed de démonstration (`seed_service.py` → `_seed_accounting()`)

Idempotent (upsert par `code`). Plan de base **français configurable** (extrait, non exhaustif, modifiable par l'utilisateur) :
- Classes 1 (Capitaux), 2 (Immos/Stocks), 4 (Tiers), 5 (Financier), 6 (Charges), 7 (Produits).
- Comptes : `101000` Capital, `401000` Fournisseurs, `411000` Clients, `445600` TVA déductible, `445700` TVA collectée, `512000` Banque, `530000` Caisse, `321000` Stock matières, `601000` Achats matières, `701000` Ventes produits finis, `603000` Charges d'inventaire, `129000` Résultat de l'exercice.
- Journaux : `ACH` (achats), `VTE` (ventes), `BQ` (banque), `CA` (caisse), `OD` (opérations diverses).
- TVA : `TVA-NORMAL` 18 % (date_start exercice, compte collecté `445700`, déductible `445600`).
- Centres de coûts : `PROD` Production, `BOUL` Boulangerie, `PAT` Pâtisserie, `ADMIN` Administration, `LOG` Logistique, `VTE` Vente.
- Exercice `2026` + 12 périodes mensuelles `2026-01` … `2026-12`, toutes `OPEN` (la période courante reste ouverte pour les tests/écritures).

## 10. Critères d'acceptation

- Le plan comptable est configurable (import + CRUD) et non hardcodé.
- Toute écriture validée est équilibrée ; le backend refuse une écriture déséquilibrée (422).
- Les factures/paiements (jalon 10), réceptions (jalon 03), inventaires (jalon 04) génèrent automatiquement les écritures comptables correctes.
- La balance et le grand livre reflètent les écritures ; totaux débit = crédit.
- La clôture de période verrouille les saisies ; la clôture d'exercice génère l'à nouveau.
- RBAC respecté (`COMPTABLE` autorisé, `OPERATEUR` en lecture seule) ; suite pytest verte.
