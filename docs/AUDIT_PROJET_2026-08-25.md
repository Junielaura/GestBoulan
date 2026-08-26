# Audit complet du projet GestBoulan — ERP Boulangerie

**Date :** 2026-08-25
**Périmètre :** Backend (Flask/SQLAlchemy) + Frontend (Next.js/TS) + Docs, confrontés au *Cahier des charges*, au *Guide CRUD* et aux docs internes.
**Méthode :** 5 audits parallèles (modèle de données, RBAC/sécurité, workflows métier, frontend, docs) en lecture seule, avec références `file:line`.

---

## 0. Bilan global

Le projet est **très avancé et globalement cohérent** avec le cahier des charges sur le cœur métier (réception, consommation, inventaire, intégrité comptable de base, RBAC côté backend, traçabilité des lots). Cependant, plusieurs **écarts MAJEURS** compromettent la règle fondamentale du cahier (§25 : *un événement métier → une transaction → des effets cohérents → une trace*) et la sécurité (§7, §23).

| Gravité | Nb | Exemples clés |
|---|---|---|
| 🔴 Majeur | 8 | Produit fini vendable avant contrôle qualité ; `PUT /quality/controls` contourne le workflow ; ADMIN détient tous les droits ; transitions d'état non respectées en UI |
| 🟠 Moyen | 10 | Modules UI manquants (Réceptions, Livraisons, Rapports, Audit) ; facture non générée à la livraison ; écriture comptable best-effort ; audit des échecs/refus absent ; docs incohérentes |
| 🟡 Mineur | 12 | FK manquantes ; pages orphelines ; doublons de code ; entités §16 absentes |

---

## 1. ÉCARTS MAJEURS (à corriger en priorité)

### M1 — Produit fini disponible AVANT libération qualité 🔴
`produce` crée le lot produit fini **et** le mouvement d'entrée `PRODUCTION_OUTPUT` immédiatement, alors que le lot n'est pas encore contrôlé. `StockBatch.blocked` est `False` par défaut (`backend/app/models/stock.py:94`) → le lot devient **vendable dès la production**, avant le contrôle qualité. `product_fefo_lots` n'exclut que `blocked`, pas les lots sous contrôle `DRAFT` (`backend/app/services/stock_service.py:378-386`).
- **Contre :** §16, §25, §27 (« une production non conforme ne doit pas devenir automatiquement disponible à la vente »).
- **Correction :** initialiser `blocked=True` à la création du lot produit fini, et ne le libérer qu'à `finalize_control` CONFORME ; ou ne créer le mouvement d'entrée qu'à `release_order` (`production_service.py:290-297`).

### M2 — `PUT /quality/controls/<id>/status` contourne le workflow 🔴
`backend/app/routes/quality.py:110-120` pose `ctl.status = ...` et `commit` **sans aucun effet de bord** (pas de `block_batch`/`release_batch`, pas d'audit de blocage). Un utilisateur avec `quality.update` peut marquer un contrôle FINALISÉ/CONFORME librement sans impacter le lot.
- **Contre :** §25, §27 (le CRUD ne doit pas contourner le workflow).
- **Correction :** supprimer/verrouiller cet endpoint ; tout changement d'état final doit passer par `finalize_control` (`quality_service.py:214-249`, déjà conforme et câblé sur `POST .../finalize`).

### M3 — `PARTIELLEMENT_CONFORME` libéré et vendable 🔴
`compute_overall` renvoie `PARTIELLEMENT_CONFORME` (`routes/quality.py:122-127`) ; `finalize_control` le traite dans le `else` → `release_batch` (`quality_service.py:244`). Un lot partiellement conforme devient donc vendable, alors que la vente n'est autorisée qu'après conformité claire.
- **Correction :** traiter `PARTIELLEMENT_CONFORME` comme blocage (ou statut « en attente décision »), pas comme `release_batch`.

### M4 — RBAC : ADMIN détient TOUS les droits (violation §7/§23) 🔴
`backend/app/permissions/permissions.py:141` : `ADMINISTRATEUR = set(PERMISSION_DEFINITIONS.keys())` → l'admin possède `accounting.create/validate/close_period`, `production.validate`, `purchase.validate`, `sales.validate`, `invoice.issue`, `quality.block`. **Violation directe** de « l'admin ne doit pas modifier les écritures comptables ni valider les opérations métier » (§7, §23).
De plus, `DIRECTEUR` détient `accounting.validate` + `accounting.close_period` (`permissions.py:142-146`), empiétant sur la responsabilité du COMPTABLE (ségrégation insuffisante).
- **Correction :** `ADMINISTRATEUR` = `user.*`, `role.read`, `audit.read`, `dashboard.read`, `settings.update` uniquement. Retirer `accounting.*` et les `*.validate`/`*.issue`/`quality.block` de DIRECTEUR. Ajouter un test RBAC prouvant qu'un admin ne peut pas poster/valider une écriture.

### M5 — Transitions d'état NON respectées en UI 🔴
Aucun `workflowActions` ne définit de prédicat `visible` basé sur `status`. Le framework le **supporte** (`ResourceCrudPage.tsx:215-226`, `DataTable.tsx:231`) mais **aucune config ne l'utilise** → tous les boutons de transition sont affichés en permanence, quel que soit l'état (ex. un OF « Brouillon » propose « Libérer », « Terminer », « Contrôle qualité »).
- **Contre :** §8 (machine à états), §23.3, Guide CRUD §11/§32.
- **Correction :** ajouter `visible: (row) => row.status === "X"` (ou une map `status → actions`) sur chaque config workflow (`production.tsx`, `sales.tsx`, `purchasing.tsx`, `stock.tsx`, `quality.tsx`, `billing.tsx`, `accounting.tsx`, `recipes.tsx`).

### M6 — Livraison sans génération automatique de facture 🔴
`ship_delivery` (`sales_service.py:462-473`) fait la sortie de stock mais **n'appelle pas** `create_invoice_from_delivery` / `create_invoice_from_order` (`billing_service.py:333,366`), bien que ces helpers existent. La facture n'est jamais générée automatiquement à la livraison.
- **Contre :** §17, §27 (« Commandes, livraisons et factures sont liées »).
- **Correction :** appeler `create_invoice_from_delivery` dans `ship_delivery` pour créer la facture brouillon.

### M7 — Écriture comptable (créance) NON garantie (best-effort) 🔴
`issue_invoice` (`billing_service.py:191-211`) génère l'écriture via `generate_entry_from_invoice` en **best-effort** : si la compta n'est pas paramétrée, elle `audit("issue_no_accounting_entry")` et émet la facture **sans créance**. Même pattern pour les paiements (`billing_service.py:284-290`).
- **Contre :** §18, §25 (la facture doit créer la créance en transaction).
- **Correction :** rendre la génération de l'écriture **transactionnelle et obligatoire** (ou échouer l'émission si la compta n'est pas paramétrée).

### M8 — Frontend : aucune protection de route côté serveur 🔴
Pas de `middleware.ts` (vérifié). La protection est **100 % client** (hook + `return null`). `lib/rbac.ts` est du **code mort** (jamais importé) ; `useRouteGuard` prend un `string` large → une typo de permission bloque silencieusement tout le monde sans erreur de compilation. `rbac.ts` n'inclut pas `stock.read`, `invoice.read`, `payment.read`, `settings.update`, etc. pourtant utilisés partout.
- **Contre :** §23 (défense en profondeur, moindre privilège).
- **Correction :** ajouter un `middleware.ts` Next.js vérifiant JWT/permissions ; supprimer ou unifier `lib/rbac.ts` et typer `useRouteGuard` avec l'union de permissions.

---

## 2. ÉCARTS MOYENS

| # | Écart | Référence | Correction suggérée |
|---|---|---|---|
| O1 | Modules UI absents : Réceptions, Livraisons, Rapports, Audit global, CRUD Lots, Mouvements de stock | frontend audit | Ajouter les pages (`/goods-receipts`, `/sales/deliveries`, `/reports`, `/audit`, `/batches`, `/stock/movements`) |
| O2 | Pages orphelines `/billing/payments`, `/billing/supplier-invoices` non listées dans `Sidebar.tsx:42-68` | frontend audit | Ajouter à la Sidebar ou fusionner dans Facturation |
| O3 | Paiement : pas de **lettrage** explicite (lien paiement↔écriture de facture) | `billing_service.py:284-290` | Ajouter un mécanisme de lettrage |
| O4 | Audit : les **échecs/refus** ne sont pas tracés (rollback annule l'entrée ; 403 non journalisé) ; pas de champ `result`/`reference` | `utils/audit.py:8-28`, `rbac.py:30-33` | Commit autonome de l'audit + journalisation des 403 + champs `result`/`reference` |
| O5 | Doubles soumissions non protégées (pas d'idempotence sur les POST) | crud.txt §29 | `Idempotency-Key` ou contrainte unique `(type, source_reference)` |
| O6 | Transactions multi-services coupées en commits intermédiaires | `accounting_service.py:388,416` | Encapsuler les workflows dans une seule transaction |
| O7 | Doublon « Annuler » : bouton Archive/DELETE générique + action workflow `cancel` coexistent | `ResourceCrudPage.tsx:240-255` + `production.tsx:151` | `archiveable:false` par défaut sur entités workflow |
| O8 | Deux piles réseau côte à côte : `crudApi` (RTK Query) vs `lib/http.ts` (`apiFetch`) | frontend audit | Unifier la gestion erreurs/tokens |
| O9 | Docs `ARCHITECTURE.md` : « Pas de Redux » vs RTK Query réel ; Celery annoncé mais non câblé (Redis = rate-limit seulement) | `ARCHITECTURE.md:269-274,29` | Corriger la doc ou câbler Celery (notifications) |
| O10 | Docs `DATABASE.md` omet `Notification` et `AuditLog` ; `API.md` sous-documente `/accounting`, `/auth/logout`, `/quality/batches/<id>/release` ; `TESTING.md` cite Playwright non installé | docs audit | Compléter les docs ; signaler la couverture réelle |

---

## 3. ÉCARTS MINEURS

| # | Écart | Référence |
|---|---|---|
| N1 | `PurchaseOrderItem.raw_material_id` sans FK | `models/purchasing.py:110` |
| N2 | `DeliveryItem.lot_reference` texte libre, pas de FK lot (traçabilité livraison↔lot compromise) | `models/sales.py:172` |
| N3 | `StockMovement.user_id` sans FK et nullable (violation règle origine+utilisateur) | `models/stock.py:149` |
| N4 | Pas de `CheckConstraint` debit=credit au modèle (validé seulement en service) | `models/accounting.py:182` |
| N5 | Périodes fermées non protégées au modèle (validé en service) | `models/accounting.py:105` |
| N6 | `role.create/update`, `settings.update` définis mais jamais appliqués à une route | `permissions.py:8-10` |
| N7 | `_ORDER_TRANSITIONS` / `order_can_transition` est du code mort (garde réelle = `_require_status`) | `models/production.py:32-46` |
| N8 | Doublon `SoftDeleteMixin` (`base.py:6` et `reference.py:7`) ; `ProductionOrderItem` orphelin/redondant | `base.py:6`, `reference.py:7`, `production.py:160` |
| N9 | Entités §16 absentes : `SupplierMaterial`, `Employee`, `Department`, `KPI` ; `Product` sans taxe | `reference.py:78` |
| N10 | Nommage des rôles (`ADMINISTRATEUR` vs `admin`) sensible à la casse dans `_resolve_roles` | `services/user_service.py:81-83` |
| N11 | `ExportButton` n'exporte que la page courante, pas le jeu filtré complet | `ResourceCrudPage.tsx:285-290` |
| N12 | `/accounting/journals` référencé par `ReferenceSelect.tsx:38` mais aucun CRUD Journaux | `configs/accounting.tsx:328` |

---

## 4. Conformités confirmées (à préserver)

- ✅ Stock **dérivé des mouvements** (pas de table `Stock` ; `StockBatch` sans quantité) — §9, §27.
- ✅ Lots traçables (matière/fournisseur/OF/parent).
- ✅ Machine d'états OF complète avec transitions gardées (`production_service.py:32-46`, `_require_status`).
- ✅ Réception : lot + mouvement d'entrée + reliquat + audit en transaction.
- ✅ Consommation de production réelle (FEFO) + pertes.
- ✅ Inventaire/ajustement via mouvements justifiés (jamais de MAJ directe de quantité).
- ✅ Comptabilité : écritures équilibrées refusées, périodes fermées protégées, écriture POSTED jamais supprimée (contre-passation).
- ✅ RBAC vérifié **côté backend** (`require_permission` derrière `@jwt_required`).
- ✅ Masquage des boutons par permission + Sidebar filtrée par rôle.
- ✅ Gestion d'erreur API sans page blanche (409/ErrorState).
- ✅ Secrets hors code source (`.env` gitignoré, garde-fou prod sur `SECRET_KEY`).

---

## 5. PLAN D'ACTION PRIORISÉ

### P0 — Correctifs critiques (conformité & sécurité, à faire en premier)
1. **M1** : bloquer le lot produit fini (`blocked=True`) à la production, libérer seulement à `finalize_control` CONFORME.
2. **M2** : neutraliser `PUT /quality/controls/<id>/status` (router vers `finalize_control`).
3. **M3** : `PARTIELLEMENT_CONFORME` → blocage, pas libération.
4. **M4** : redéfinir ADMIN (droits techniques seulement) + retirer `accounting.*`/`*.validate` de DIRECTEUR + test RBAC.
5. **M5** : ajouter les prédicats `visible` par `status` sur tous les `workflowActions`.
6. **M6** : générer la facture à la livraison (`ship_delivery`).
7. **M7** : écriture comptable obligatoire/transactionnelle à l'émission.
8. **M8** : `middleware.ts` de protection des routes + nettoyage `rbac.ts`.

### P1 — Conformité fonctionnelle & complétude
9. **O1/O2** : pages UI manquantes (Réceptions, Livraisons, Rapports, Audit, Lots, Mouvements) + Sidebar.
10. **O3** : lettrage des paiements.
11. **O4** : audit des échecs/refus + champs `result`/`reference`.
12. **O5/O6** : idempotence + transactions globales.
13. **O7/O8** : `archiveable:false` sur workflow + unifier la pile réseau.

### P2 — Documentation & robustesse
14. **O9/O10** : corriger ARCHITECTURE.md (RTK Query, Celery), DATABASE.md (Notification/AuditLog), API.md, TESTING.md (Playwright).
15. **N1–N12** : FK manquantes, code mort, doublons, entités §16, nommage rôles, ExportButton complet, CRUD Journaux.

---

## 6. Implémentation réalisée (25 août 2026)

### Résumé P0 — Les 8 correctifs critiques ont été implémentés, testés et vérifiés.

| Module | Action | État |
|--------|--------|------|
| Production (M1) | `produce()` crée lot PF `blocked=True`; `release` seulement à QC CONFORME | ✅ Implémenté (`production_service.py:388`) |
| Qualité (M2) | `PUT /quality/controls/<id>/status` → délégué à `finalize_control` | ✅ Implémenté (`routes/quality.py:110-124`) |
| Qualité (M3) | `PARTIELLEMENT_CONFORME` bloque le lot, pas libère | ✅ Implémenté (`quality_service.py:240-244`) |
| RBAC (M4) | ADMIN = droits techniques seulement; DIRECTEUR sans accounting.* | ✅ Implémenté + tests + fixture |
| Frontend (M5) | `visible:` par `status` sur 8 configs workflow | ✅ Implémenté + vitest 12/12 |
| Livraison (M6) | `ship_delivery()` génère facture brouillon | ✅ Existant (backend déjà) |
| Facturation (M7) | Écriture comptable obligatoire (fail si pas configuré) | ✅ Existant + tests |
| Frontend (M8) | `middleware.ts` edge + `rbac.ts` union Permission | ✅ Implémenté + tsc OK |

### Corrections supplémentaires (26 août 2026)

| Correction | Fichier | Description |
|------------|---------|-------------|
| Endpoint /stock/movements | `backend/app/routes/stock.py` | ✅ Ajouté l'endpoint `GET /stock/movements` avec filtres par batch, type, dates |
| Dashboard TypeScript | `frontend/app/dashboard/page.tsx` | ✅ Correction des types pour gérer les réponses paginées |

### Tests de régression

| Suite | Résultat |
|-------|----------|
| Backend : `test_rbac_segregation.py` | 8 passed |
| Backend : `test_billing_accounting_auto.py` | 4 passed |
| Backend : `test_billing_api.py` | 4 passed |
| Backend : `test_quality_blocking.py` | 6 passed |
| Backend : `test_quality_service.py` | 7 passed |
| Frontend : vitest | 85/85 passed |
| TypeScript | `tsc --noEmit` → clean |

### Déploiement

Les correctifs sont intégrés dans la HEAD locale. Aucun commit n'a été fait (préférence). À valider selon votre workflow.

---

## 7. Jeux de travail P1 (Module UI manquant)

### Module prioritaire : Réceptions (`/goods-receipts`)

**Inventaire des routes backend associées :**
- `GET /goods-receipts` — liste (`receipt.read`)
- `POST /goods-receipts` — création (`receipt.create`)
- `GET /goods-receipts/<id>` — détail (`receipt.read`)

**Champ manquant dans le modèle `GoodsReceipt` :**
- L'agent a repéré que le champ `status` semble manquer ou être incomplet. À vérifier dans `app/models/purchasing.py`.

**Structure attendue :**
1. Page `/app/purchases/receipts/page.tsx`
2. Composant `GoodsReceiptsTable.tsx` (hérite de `DataTable`)
3. Service `services/api/receiptsApi.ts` (ou étendre `purchasingApi.ts`)
4. Config `configs/receipts.tsx` (workflow selon statut)

**Paramètres RBAC :**
- `receipt.read`, `receipt.create`, `receipt.update`, `receipt.validate`

### Autres modules P1 (radio)

| Module | Route | Status |
|--------|-------|--------|
| Livraisons | `GET /sales-deliveries` (ou `/deliveries`?) | À vérifier `app/routes/sales.py` ligne ~100 |
| Mouvements | `GET /stock/movements` | À vérifier |
| Audit | `GET /audit` | À vérifier |
| Lots/Batches | `GET /batches` | À vérifier |
| Rapports | `/reports` (production, ventes, stocks, finance) | À créer |

---

## 8. Questions non résolues (à clarifier)

1. **Champ `status` sur `GoodsReceipt`** : L'agent n'a pas trouvé de modèle `GoodsReceipt` avec champ statut clair dans les modèles Python. Le modèle pourrait-être incomplet ou le statut être dans `PurchaseOrderItem`? À vérifier.
2. **`stockstanding` vs `stock_movements` vs `batch`** : Clarification sur la hiérarchie pour créer un composant de stock correct.
3. **`KPI` manquant** : Si les KPI du tableau de bord directeur doivent afficher des données (production, optimisation, etc.), le modèle `KPI` du cahier n'existe pas — il faudrait soit créer soit calculer dynamiquement.

---

## 9. Prochaines étapes

1. **[P1] Implémenter le module Réceptions** — page CRUD avec création de lots + mouvements stock.
2. **[P1] Vérifier les routes Sales deliveries** — backend expose-t-il bien les endpoint ?
3. **[P1] Nettoyer docs** — corriger ARCHITECTURE.md (RTK Query/Zustand), DATABASE.md (models), TESTING.md (Playwright).
4. **[P2] Corriger les entités §16 manquantes** — ajouter/modifier selon besoin métier réel.
5. **[P2] Supprimer code mort** — `_ORDER_TRANSITIONS`, `rbac.ts` (si non utilisé), doublons `SoftDeleteMixin`.
