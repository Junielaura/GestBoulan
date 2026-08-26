# Comptabilité

## Plan comptable

- `Account` : 5 types (`ACTIF`, `DETTE`, `CAPITAL`, `REVENUS`, `DEPENSE`), hiérarchie via `parent_id`.
- `FiscalYear` → `AccountingPeriod` (exercice → périodes, ouvertes/fermées).
- `Journal` : 5 types (`GENERAL`, `ACHAT`, `VENTE`, `BANQUE`, `CAISSE`).
- `TaxRate` : taux de TVA (0/5/10/20 %). La TVA est **configurable** : `billing_service._resolve_tax_rate()` lit le `TaxRate` actif et valide, sinon `DEFAULT_TAX_RATE` de la config, sinon 20 % par défaut.
- Comptes de tiers : `CustomerAccount` (classe 411, actif), `SupplierAccount` (classe 401, dette), `BankAccount`, `CashRegister`.

## Écritures

- `JournalEntry` (statut `brouillon` / `postee` / `annulee`) + `JournalEntryLine` (chaque ligne : `account_id`, `debit`, `credit`).
- Le solde est **dérivé** (somme des lignes), jamais stocké.
- Contrainte d'équilibre débit = crédit (double partie).
- `reverse_journal_entry` permet la contre-passation (annulation).

## Génération automatique d'écritures

Activée en best-effort lors de la facturation (ne fait pas échouer la facture si la compta n'est pas paramétrée) :

- `generate_entry_from_invoice` :
  - **Client** → journal `VENTE` : débit compte client (411), crédit compte de produits (701).
  - **Fournisseur** → journal `ACHAT` : débit compte de charge (601), crédit compte fournisseur (401).
  - Si le compte de tiers n'existe pas, il est **auto-créé** (`_ensure_customer_account` / `_ensure_supplier_account`).
- `generate_entry_from_payment` : règlement client/fournisseur → débit/comptat du compte de trésorerie (banque/caisse, type `ACTIF`), contrepartie le compte de tiers.
- `generate_entry_from_expense` : note de frais.

## Clôture & rapports

- La période fermée (`is_closed=True`) bloque toute nouvelle écriture (`PERIOD_CLOSED`).
- Rapports (sur écritures `postee` uniquement) : balance, grand livre, bilan, compte de résultat (`/accounting/reports`).
