# Spec — Correction des bugs critiques d'intégrité métier (GestBoulan ERP)

**Date** : 2026-08-24
**Référence** : Cahier des charges §6 (règles de gestion), Guide CRUD §25/§30 (interconnexion), PROMPT MAÎTRE §27/§34/§42/§70
**Portée** : restaurer la règle fondamentale « un événement métier → transaction → effets cohérents sur les autres modules → trace d'audit » pour la chaîne vente → livraison → stock et facturation → paiement → comptabilité, la TVA configurable, la production → qualité, la sécurité du reset de mot de passe, et le stub de la page factures fournisseur.

## Contexte / problème
L'audit (2026-08-24) a révélé que les fondations (RBAC, soft-delete, audit, transactions stock, architecture CRUD front) respectent les normes, mais que plusieurs workflows « métier » ne produisent pas leurs effets inter-modules :
- La vente et la livraison ne génèrent aucun mouvement de stock (une livraison expédiée ne décrémente pas le stock).
- L'annulation d'une commande ne libère pas le stock réservé.
- L'émission d'une facture et l'enregistrement d'un paiement ne génèrent pas d'écriture comptable.
- La TVA est codée en dur à 20 % alors qu'un référentiel `TaxRate` configurable existe.
- La transition production → qualité ne crée pas de contrôle qualité.
- `forgot-password` renvoie le reset token en réponse (faille).
- La page factures fournisseur passe un tableau de fournisseurs vide (stub cassé).

## Corrections

### C1 — TVA configurable
- Fichiers : `backend/app/services/billing_service.py` (lignes ~125-126, ~152)
- Approche : ajouter `resolve_tax_rate(invoice_date)` qui renvoie le `TaxRate` actif et valide à la date (fallback sur un taux par défaut configurable via settings/env). Stocker le taux appliqué sur la facture (figé au calcul — règle 11 du cahier). Supprimer `invoice.tax_amount = invoice.subtotal * Decimal("0.20")`.

### C2 — Mouvements de stock sur vente/livraison
- Fichiers : `backend/app/services/stock_service.py` (nouvelles fonctions), `backend/app/services/sales_service.py`
- Approche :
  - `reserve_for_order(order)` → mouvement `RESERVATION` (marque quantité réservée par lot).
  - `ship_for_delivery(delivery)` → mouvement `SALE` (OUT) en sortie de lots (pick FEFO), garde contre stock insuffisant / lot bloqué, audit.
  - Câblage depuis `reserve_sales_order`, `ship_sales_order`, `ship_delivery`.

### C3 — Libération du stock à l'annulation
- Fichiers : `backend/app/services/sales_service.py:306`
- Approche : `cancel_sales_order` annule les réservations (rend le stock disponible + audit) à la place du `# TODO`.

### C4 — Écritures comptables automatiques (facture & paiement)
- Fichiers : `backend/app/services/billing_service.py`, `backend/app/services/accounting_service.py`
- Approche :
  - `issue_invoice` génère l'écriture (débiteur client / vente + TVA) en réutilisant `generate_entry_from_invoice` (actuellement dead code).
  - `record_payment` génère l'écriture banque/caisse + baisse de la créance.
  - Équilibre débit = crédit vérifié (déjà présent dans `post_journal_entry`).

### C5 — Production → Qualité (création auto du contrôle)
- Fichiers : `backend/app/services/production_service.py` (`to_quality`)
- Approche : à la transition vers `CONTROLE_QUALITE`, créer automatiquement un `QualityControl` lié au lot produit fini (comme le fait déjà le blocage qualité en aval).

### C6 — Sécurité `forgot-password`
- Fichiers : `backend/app/routes/auth.py`, `backend/app/services/auth_service.py`
- Approche : ne jamais renvoyer le reset token en réponse ; log dev conditionnel (`FLASK_ENV`/`DEBUG`/`APP_DEBUG`).

### C7 — Stub `supplier-invoices`
- Fichiers : `frontend/app/billing/supplier-invoices/page.tsx:104`
- Approche : charger la vraie liste des fournisseurs via `getSuppliers()` au lieu de `suppliers={[]}`.

## Critères d'acceptation
- Une livraison expédiée décrémente le stock (mouvement `SALE` tracé) ; l'annulation d'une commande rend le stock réservé.
- `issue` d'une facture crée une écriture équilibrée ; `pay` crée l'écriture de règlement.
- La TVA appliquée = taux `TaxRate` actif (non plus 20 % en dur).
- `to_quality` crée un `QualityControl`.
- `forgot-password` ne renvoie pas de token en réponse.
- La page factures fournisseur affiche un sélecteur de fournisseur peuplé.

## Tests (style existant)
- `backend/tests/test_sales_stock_integration.py` : réservation → expédition → stock↓ → annulation → stock↑.
- `backend/tests/test_billing_accounting_auto.py` : issue → écriture ; payment → écriture.
- `backend/tests/test_production_quality_auto.py` : to-quality → QualityControl créé.
- `backend/tests/test_tax_configurable.py` : TVA since `TaxRate`.
- `frontend/tests/components/SupplierInvoiceForm.test.tsx` : mis à jour pour fournisseurs peuplés.

## Hors périmètre (vagues ultérieures)
UI manquantes (réceptions, lots, livraisons, rapports comptables), docs manquantes (API/SECURITY/ACCOUNTING/...), dead code frontend (lib/auth.ts, lib/rbac.ts), entités PurchaseRequest / stock transfers / notifications.
