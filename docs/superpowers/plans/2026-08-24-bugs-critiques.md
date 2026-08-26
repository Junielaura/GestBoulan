# Plan — Correction des bugs critiques d'intégrité métier (GestBoulan ERP)

**Spec** : `docs/superpowers/specs/2026-08-24-bugs-critiques-design.md`
**Date** : 2026-08-24

## Tâches (ordre d'exécution)

### T1 — C1 TVA configurable
- Lire `billing_service.py`, `accounting.py` (modèle `TaxRate`), `settings`/config.
- Ajouter `resolve_tax_rate(invoice_date)` dans `billing_service.py`.
- Remplacer les deux `Decimal("0.20")` par le taux résolu ; stocker le taux sur la facture.
- **Fait quand** : `test_tax_configurable.py` passe ; plus aucune référence à `0.20` en dur.

### T2 — C2/C3 Mouvements de stock vente/livraison + libération
- Lire `stock_service.py` (patterns `consume`/`produce`), `sales_service.py`, modèles `StockMovement`/`StockBatch`/`SalesOrder`/`Delivery`.
- Ajouter `reserve_for_order`, `ship_for_delivery`, `release_reservation` dans `stock_service.py` (transaction + verrou + audit).
- Câbler dans `sales_service.reserve_sales_order`, `ship_sales_order`, `cancel_sales_order`, et `ship_delivery`.
- **Fait quand** : `test_sales_stock_integration.py` passe (réservation → expédition ↓ stock → annulation ↑ stock).

### T3 — C4 Compta auto facture & paiement
- Lire `accounting_service.py` (`generate_entry_from_invoice`, `post_journal_entry`), `billing_service.py` (`issue_invoice`, `record_payment`).
- Faire appel à la génération d'écriture depuis `issue_invoice` (réutiliser helper existant, supprimer le dead code orphelin si besoin).
- `record_payment` → écriture banque/caisse + baisse créance.
- **Fait quand** : `test_billing_accounting_auto.py` passe (issue → écriture équilibrée ; pay → écriture).

### T4 — C5 Production → Qualité auto
- Lire `production_service.py` (`to_quality`), `quality_service.py` (création `QualityControl`).
- Créer le `QualityControl` lié au lot produit fini dans `to_quality`.
- **Fait quand** : `test_production_quality_auto.py` passe.

### T5 — C6 Sécurité forgot-password
- Lire `auth.py` + `auth_service.py`.
- Ne pas retourner le token ; log dev conditionnel.
- **Fait quand** : `test_auth.py` (ou nouveau test) vérifie l'absence de token en réponse.

### T6 — C7 Stub supplier-invoices (front)
- Lire `frontend/app/billing/supplier-invoices/page.tsx`.
- Charger `getSuppliers()` et peupler `suppliers`.
- **Fait quand** : `SupplierInvoiceForm.test.tsx` mis à jour passe.

### T7 — Tests & vérification
- Ajouter les tests backend (T1-T5) et mettre à jour le test front (T6).
- Lancer `pytest` (backend) et `npm test` (front) ; lint.
- **Fait quand** : suites vertes, lint propre.

## Vérification finale
- `cd backend && python -m pytest` → vert.
- `cd frontend && npm test` → vert.
- Aucune régression sur les tests existants (`test_receipt_stock_integration`, `test_audit_billing`, `test_audit_sales`, `test_accounting_*`).
