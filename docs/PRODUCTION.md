# Production

## Modèle

- `WorkCenter` : centre de charge (capacité `capacity_hours_per_day`).
- `ProductionOrder` (OF-, Ordre de Fabrication) avec `ProductionConsumption`, `ProductionOutput`, `ProductionLoss`, `ProductionSchedule`.
- `Recipe` + `RecipeVersion` (**immutable**) + `RecipeIngredient`. La version de gamme est figée à la création de l'OF.

## Cycle de vie (OF)

`BROUILLON` → `PLANIFIÉ` → `VALIDÉ` → `PRÉPARATION` → `EN_PRODUCTION` → `CONTRÔLE_QUALITÉ` → `TERMINÉ` → `LIBÉRÉ`
(+ `ANNULÉ`).

- Transitions illégales → `409 CONFLICT`.
- `validate` exige `check_availability` (disponibilité des matières en stock).
- `consume` : sortie FEFO des matières (`FOR UPDATE` anti-négatif).
- `produce` : crée un `StockBatch` produit fini + mouvement d'entrée ; le rendement et les pertes sont recalculés.
- `to-quality` : crée automatiquement un `QualityControl` (cible `BATCH`) pour **chaque lot produit**, déclenchant le contrôle qualité.
- `planning(window)` et `alerts(window)` exposent le plan et les alertes (matières manquantes, retards).

## Intégration

- Production → Stock : consommation (sortie) et production (entrée de lot fini).
- Production → Qualité : création des contrôles à `to-quality`.
- Qualité → Stock : un contrôle `NON_CONFORME` peut bloquer le lot (`block_batch`).
