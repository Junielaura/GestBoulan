# Stock

## Principe

Le stock n'est **jamais stocké** : il est dérivé des `StockMovement`. La quantité d'un lot est la somme algébrique de ses mouvements (`batch_qty`). De même pour une matière (`material_stock`, `material_available`).

## Lots (FEFO)

- `StockBatch` : `product_id` ou `material_id`, `expiry_date`, `blocked`, `parent_batch_id` (traçabilité).
- `fefo_lots` / `product_fefo_lots` : sélection des lots non bloqués triés par date de péremption croissante (FEFO).

## Mouvements

- `StockMovementDirection` : `in` / `out`.
- `StockMovementType` : `receipt`, `adjustment`, `inventory`, `production_consume`, `production_output`, `sale`, `reservation`.
- Sortie garantie (`_apply_out_guarded`, `ship_product_for_delivery`) : `SELECT ... FOR UPDATE` → `409 INSUFFICIENT_STOCK` (sécurisé en concurrence) ; `BATCH_BLOCKED` si le lot est bloqué.

## Réservation (ventes)

- `reserve_product_for_order` : créé des mouvements `RESERVATION` (out) par lot FEFO → bloque physiquement le stock.
- `release_reservation_for_order` : annulation → mouvements `RESERVATION` (in) qui libèrent.
- `ship_product_for_delivery` : expédition → mouvements `SALE` (out) + libération de la réservation.

## Entrées / ajustements / inventaires

- Réception marchandise (`receive_stock_from_receipt_at_create`) : crée le lot + mouvement d'entrée.
- Ajustement (`StockAdjustment`) et inventaire (`StockInventory`) : génèrent les mouvements uniquement à la validation / complétion.
