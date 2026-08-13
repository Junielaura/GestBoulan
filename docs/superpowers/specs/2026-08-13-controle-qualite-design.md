# Design — Jalon 08 : Contrôle Qualité

Date : 2026-08-13
Branche : `feature/erp-mvp`
Dépend de : jalons 04 (stock/batch), 05 (recettes), 06 (production), 07 (traçabilité)
Débute la : jalon 08
Note portée : protection `BATCH_BLOCKED` au niveau stock/production pour ce jalon ; la protection vente est laissée au jalon 09.

## Objectif

Vérifier la conformité des lots (matières et produits finis) et des OF selon des critères paramétrables, bloquer automatiquement un lot `NON_CONFORME` (et sa cascade via jalon 07), et permettre sa libération par la qualité (`CONFORME` / `PARTIELLEMENT_CONFORME` / libération manuelle). Garantir qu’un lot bloqué n’est ni consommé ni produit tant qu’il n’est pas libéré.

## Décisions clés

- **Blocage stock** : `stock_service.block_batch(batch_id, reason, user_id)` / `release_batch(...)` posent/lèvent `StockBatch.blocked` + `audit()`.
- **Exclusion lots bloqués** : `lots_by_fifo`/`material_available`/`_fefo_lots` excluent `blocked=True` → sortie ciblant un lot bloqué lève `ConflictError(code=BATCH_BLOCKED)` (409).
- **Finalize** : `NON_CONFORME` → `block_batch` + `traceability_service.impact_of_blocked_batch(apply=True)` (cascade j7) ; `CONFORME` ou `PARTIELLEMENT_CONFORME` → `release_batch`. `release_batch` manuel (qualiticien) dispo pour libérer un lot `NON_CONFORME`.
- **Statut global** d’un contrôle : `NON_CONFORME` si ≥1 NON_CONFORME, `PARTIELLEMENT_CONFORME` si mixte CONFORME/Partiel sans NON_CONFORME, sinon `CONFORME`.
- **RBAC** : rôle existant `RESPONSABLE_QUALITE` (code démo `qualite`) = création/finalisation/libération + lecture ; permissions `quality.criterion.read/create`, `quality.control.read/create/finalize`, `quality.batch.release` ; `RESPONSABLE_PRODUCTION`/`DIRECTEUR` lecture ; `ADMIN` tout. (Pas de nouveau rôle — on réutilise `RESPONSABLE_QUALITE`.)
- **Audit** sur create/record/finalize/release.
- **Tests** pytest, isolés (`_reset_db` autouse), FEFO réel.

## Modèles (`models/quality.py`)

- `QualityCriterion` : code unique (`ASPECT`/`COULEUR`/`POIDS`/...), target_type `BATCH|ORDER`, category, type `CHOICE|NUMERIC|BOOLEAN`, `value_min`/`value_max`/`unit`, soft-delete, audit.
- `QualityControl` : cible lot OU OF (mutuellement exclusif), `UNIQUE(reference)`, statut `DRAUGHT|FINALISED` (+ `FINALISEE`), motif blocage, soft-delete, audit.
- `QualityResult` : control + criterion, resultat `CONFORME|NON_CONFORME|PARTIELLEMENT_CONFORME`, notes, `UNIQUE(control_id, criterion_id)`.
- Enums : `QualityResultStatus`, `QualityControlStatus`, `QualityTargetType`, `QualityCriterionCategory`, `QualityCriterionType`.

## Service (`services/quality_service.py`)

- `create_control(target_type, batch_id=None, order_id=None, criterion_ids=None)` (auto-inclut tous les critères du type par défaut).
- `record_result(control_id, criterion_id, status, notes=None)` — erreurs `CONTROL_NOT_FOUND`/`CRITERION_NOT_FOUND`/`CONTROL_FINALISED`.
- `_line_status`/`_compute_global` → statut global.
- `finalize_control(control_id)` → calcul statut ; NON_CONFORME → block+cascade ; sinon release ; statut contrôle FINALISEE.
- `release_batch(batch_id, reason, user_id)` (qualiticien) → libère lot bloqué + audit.
- `list_controls(...)`.

## Stock impacté (`services/stock_service.py`)

- `block_batch(batch_id, reason=None, user_id=None)` : BATCH_NOT_FOUND, BATCH_NOT_AVAILABLE si déjà bloqué, `blocked=True`, audit.
- `release_batch(batch_id, reason=None, user_id=None)` : libère + audit.
- `_fefo_lots(quantity, exclude_blocked=True)` / `material_available` excluent les lots bloqués.

## Routes + RBAC (`routes/quality.py`)

- `GET/POST /quality/criteria`, `GET/POST /quality/controls`, `GET /quality/controls/<id>`, `POST /quality/controls/<id>/results`, `POST /quality/controls/<id>/finalize`, `POST /quality/batches/<id>/release`.
- RBAC sur chaque endpoint ; flasgger tag `Quality`.

## Seed

- `seed_service._seed_quality()` idempotent : critères démo (aspect, couleur, odeur, texture, poids, emballage, étiquetage, conformité) + contrôle simple si un lot produit dispo.

## Tests

- `test_quality_models.py` : contraintes, unicité, calcul statut.
- `test_quality_service.py` : blocage auto NON_CONFORME, libération PARTIELLEMENT_CONFORME/CONFORME, cascade j7 idempotente, 409/422.
- `test_quality_api.py` : CRUD, finalize, release, lot NON_CONFORME non consommable (409 BATCH_BLOCKED via consume), RBAC (qualiticien 200/finalize/release, OP 403, resp_prod lecture).
- `test_seed.py` : critères + contrôles démo.

## Docs

- Section « Contrôle Qualité (jalon 08) » dans `docs/ARCHITECTURE.md` (modèles, service, API, intégrations stock/production/traçabilité, permissions, portée vente jalon 09).

## Critères de succès

- Suite pytest verte (jalons 1-7 + 08).
- Lot `NON_CONFORME` → `blocked=True` + cascade atomique via jalon 07 ; lot bloqué refusé en sortie (`BATCH_BLOCKED`, 409) par `material_available`/`lots_by_fifo`.
- `CONFORME`/`PARTIELLEMENT_CONFORME` libère ; `release_batch` libère manuellement.
- RBAC + audit sur chaque opération.
