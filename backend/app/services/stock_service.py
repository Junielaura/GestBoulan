from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import Integer, cast, func, text

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.reference import RawMaterial
from app.models.stock import (
    AdjustmentStatus, InventoryStatus, StockAdjustment, StockAdjustmentLine,
    StockBatch, StockInventory, StockInventoryLine, StockLocation,
    StockMovement, StockMovementDirection, StockMovementType,
)
from app.utils.audit import audit

_DEFAULT_LOCATION_CODE = "DEFAULT"

_REF_LOCK_KEYS = {"LOT": 41, "ADJ": 42, "INV": 43}


def ensure_default_location():
    loc = StockLocation.query.filter_by(code=_DEFAULT_LOCATION_CODE).first()
    if not loc:
        loc = StockLocation(code=_DEFAULT_LOCATION_CODE, label="Défaut / Usine principale", is_default=True)
        db.session.add(loc)
        db.session.flush()
    return loc


def _default_location_id():
    return ensure_default_location().id


def batch_qty(batch_id):
    """Solde signé d'un lot : les entrées ajoutent, les sorties soustraient."""
    return db.session.query(
        func.coalesce(
            func.sum(db.case((StockMovement.direction == StockMovementDirection.IN, StockMovement.quantity), else_=-StockMovement.quantity)), 0
        )
    ).filter(StockMovement.batch_id == batch_id).scalar()


def material_stock(material_id, location_id=None):
    query = db.session.query(
        func.coalesce(func.sum(db.case((StockMovement.direction == StockMovementDirection.IN, StockMovement.quantity), else_=-StockMovement.quantity)), 0)
    ).join(StockBatch, StockBatch.id == StockMovement.batch_id).filter(StockBatch.material_id == material_id)
    if location_id is not None:
        query = query.filter(StockBatch.location_id == location_id)
    return query.scalar()


def material_available(material_id):
    return material_stock(material_id)


def product_stock(product_id, location_id=None):
    query = db.session.query(
        func.coalesce(func.sum(db.case((StockMovement.direction == StockMovementDirection.IN, StockMovement.quantity), else_=-StockMovement.quantity)), 0)
    ).join(StockBatch, StockBatch.id == StockMovement.batch_id).filter(StockBatch.product_id == product_id)
    if location_id is not None:
        query = query.filter(StockBatch.location_id == location_id)
    return query.scalar()


def product_available(product_id):
    return product_stock(product_id)


def create_batch(material_id=None, location_id=None, expiry_date=None, external_reference=None,
                 supplier_id=None, commit=True, product_id=None):
    if material_id is not None and product_id is not None:
        raise ValidationError(
            "Un lot ne peut référencer qu'une matière première OU un produit fini.",
            code="INVALID_BATCH_TARGET",
        )
    if material_id is None and product_id is None:
        raise ValidationError("Une matière première ou un produit fini est requis.", code="INVALID_BATCH_TARGET")
    if material_id is not None:
        material = db.session.get(RawMaterial, material_id)
        if not material:
            raise ValidationError(f"Matière première introuvable : {material_id}", code="UNKNOWN_RAW_MATERIAL")
    if product_id is not None:
        from app.models.reference import Product
        product = db.session.get(Product, product_id)
        if not product:
            raise ValidationError(f"Produit fini introuvable : {product_id}", code="UNKNOWN_PRODUCT")
    if location_id is None:
        location_id = _default_location_id()
    location = db.session.get(StockLocation, location_id)
    if not location:
        raise ValidationError(f"Emplacement introuvable : {location_id}", code="UNKNOWN_LOCATION")
    if isinstance(expiry_date, str):
        from datetime import datetime as _dt
        expiry_date = _dt.fromisoformat(expiry_date)
    if expiry_date and expiry_date.tzinfo is None:
        expiry_date = expiry_date.replace(tzinfo=timezone.utc)
    if expiry_date and expiry_date < datetime.now(timezone.utc):
        raise ValidationError("La date d'expiration ne peut être antérieure à aujourd'hui.", code="INVALID_EXPIRY")
    if external_reference is not None:
        existing = StockBatch.query.filter_by(
            material_id=material_id, product_id=product_id, external_reference=external_reference
        ).first()
        if existing:
            return existing
    batch = StockBatch(
        reference=_next_batch_ref("LOT", material_id),
        material_id=material_id, product_id=product_id, location_id=location_id,
        expiry_date=expiry_date, external_reference=external_reference, supplier_id=supplier_id,
    )
    db.session.add(batch)
    db.session.flush()
    if commit:
        audit("create", "stock", "StockBatch", batch.id, new_values={"reference": batch.reference})
        db.session.commit()
    return batch


def _lock_ref(prefix):
    db.session.execute(
        text("SELECT pg_advisory_xact_lock(:key)"),
        {"key": _REF_LOCK_KEYS[prefix]},
    )


def _next_batch_ref(prefix, material_id):
    _lock_ref(prefix)
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    like = f"{prefix}-{today}-%"
    max_suffix = db.session.query(
        func.max(cast(func.right(StockBatch.reference, 4), Integer))
    ).filter(StockBatch.reference.like(like)).scalar()
    nxt = (max_suffix or 0) + 1
    return f"{prefix}-{today}-{nxt:04d}"


def _next_ref(prefix):
    _lock_ref(prefix)
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    table = StockAdjustment if prefix == "ADJ" else StockInventory
    like = f"{prefix}-{today}-%"
    max_suffix = db.session.query(
        func.max(cast(func.right(table.reference, 4), Integer))
    ).filter(table.reference.like(like)).scalar()
    nxt = (max_suffix or 0) + 1
    return f"{prefix}-{today}-{nxt:04d}"


def _insert_movement(batch_id, direction, movement_type, quantity, reference=None, unit_cost=None, notes=None):
    mvt = StockMovement(
        batch_id=batch_id, direction=direction, movement_type=movement_type,
        quantity=quantity, reference=reference, unit_cost=unit_cost, notes=notes,
    )
    db.session.add(mvt)
    return mvt


def _lock_batch(batch_id):
    return db.session.execute(
        text("SELECT id FROM stock_batches WHERE id = :id FOR UPDATE"),
        {"id": batch_id},
    ).fetchone()


def _lock_adjustment(adjustment_id):
    return db.session.execute(
        text("SELECT id FROM stock_adjustments WHERE id = :id FOR UPDATE"),
        {"id": adjustment_id},
    ).fetchone()


def _lock_inventory(inventory_id):
    return db.session.execute(
        text("SELECT id FROM stock_inventories WHERE id = :id FOR UPDATE"),
        {"id": inventory_id},
    ).fetchone()


def _apply_out_guarded(batch_id, quantity, movement_type, reference=None, notes=None):
    _lock_batch(batch_id)
    batch = db.session.get(StockBatch, batch_id)
    if batch is not None and getattr(batch, "blocked", False):
        raise ConflictError(
            f"Impossible de consommer le lot {batch_id} : il est bloque.",
            code="BATCH_BLOCKED",
        )
    if batch_qty(batch_id) < quantity:
        raise ConflictError(f"Stock insuffisant pour le lot {batch_id}.", code="INSUFFICIENT_STOCK")
    return _insert_movement(batch_id, StockMovementDirection.OUT, movement_type, quantity, reference=reference, notes=notes)


def _material_id_from_po_item(po, po_item_id):
    for it in po.items:
        if it.id == po_item_id:
            return it.raw_material_id
    raise NotFoundError("Ligne de commande introuvable.", code="PO_ITEM_NOT_FOUND")


def _unit_price_from_po_item(po, po_item_id):
    for it in po.items:
        if it.id == po_item_id:
            return it.unit_price
    raise NotFoundError("Ligne de commande introuvable.", code="PO_ITEM_NOT_FOUND")


def receive_stock_from_receipt_at_create(receipt, po):
    """Entrée de stock automatique lors de la création d'une réception.

    Lit les quantités depuis ``receipt.items`` et crée un lot par réception
    (``external_reference=receipt.reference``) afin de préserver le traçage
    des lots. Ne commit pas : le commit est assuré par l'appelant.
    """
    movements = []
    for item in receipt.items:
        if item.quantity_received <= 0:
            raise ValidationError(
                "La quantité reçue doit être strictement positive.",
                code="INVALID_RECEIPT_QUANTITY",
            )
        material_id = _material_id_from_po_item(po, item.purchase_order_item_id)
        unit_cost = _unit_price_from_po_item(po, item.purchase_order_item_id)
        batch = create_batch(
            material_id=material_id,
            location_id=_default_location_id(),
            external_reference=receipt.reference,
            supplier_id=po.supplier_id,
            commit=False,
        )
        movements.append(_insert_movement(
            batch.id, StockMovementDirection.IN, StockMovementType.RECEIPT,
            item.quantity_received, reference=receipt.reference, unit_cost=unit_cost,
        ))
    db.session.add_all(movements)
    return movements


def receive_stock_from_receipt(receipt_id, reference, items, location_id):
    """Entrée de stock liée à une réception. items : liste de dicts (material_id, quantity, unit_cost)."""
    movements = []
    for item in items:
        material_id = item["material_id"]
        quantity = Decimal(item["quantity"])
        if quantity <= 0:
            raise ValidationError("La quantité reçue doit être positive.", code="VALIDATION_ERROR")
        unit_cost = item.get("unit_cost")
        batch = create_batch(material_id, location_id)
        movements.append(
            _insert_movement(batch.id, StockMovementDirection.IN, StockMovementType.RECEIPT, quantity, reference=reference, unit_cost=unit_cost)
        )
    db.session.commit()
    return movements


def adjust_create(data):
    reason = data.get("reason")
    if not reason:
        raise ValidationError("Le motif est requis.", code="VALIDATION_ERROR")
    adj = StockAdjustment(reference=_next_ref("ADJ"), reason=reason)
    for line in data.get("lines", []):
        qty = Decimal(line["quantity"])
        if qty <= 0:
            raise ValidationError("La quantité doit être positive.", code="VALIDATION_ERROR")
        batch = db.session.get(StockBatch, line["batch_id"])
        if not batch:
            raise ValidationError(f"Lot introuvable : {line['batch_id']}", code="UNKNOWN_BATCH")
        direction = line["direction"]
        if isinstance(direction, str):
            direction = StockMovementDirection[direction.upper()]
        adj.lines.append(StockAdjustmentLine(
            batch_id=line["batch_id"], direction=direction, quantity=qty,
            unit_cost=line.get("unit_cost"),
        ))
    db.session.add(adj)
    audit("create", "stock", "StockAdjustment", adj.id, new_values={"reference": adj.reference})
    db.session.commit()
    return adj


def adjust_validate(adjustment_id):
    _lock_adjustment(adjustment_id)
    adj = db.session.get(StockAdjustment, adjustment_id)
    if not adj:
        raise NotFoundError("Fiche d'ajustement introuvable.", code="ADJUSTMENT_NOT_FOUND")
    if adj.status != AdjustmentStatus.DRAFT:
        raise ConflictError("Seule une fiche brouillon peut être validée.", code="ADJUSTMENT_NOT_VALIDATABLE")
    for line in adj.lines:
        if line.direction == StockMovementDirection.OUT:
            _apply_out_guarded(line.batch_id, line.quantity, StockMovementType.ADJUSTMENT, reference=adj.reference)
        else:
            _insert_movement(line.batch_id, StockMovementDirection.IN, StockMovementType.ADJUSTMENT, line.quantity, reference=adj.reference, unit_cost=line.unit_cost)
    adj.status = AdjustmentStatus.VALIDATED
    adj.validated_at = datetime.now(timezone.utc)
    audit("validate", "stock", "StockAdjustment", adj.id, new_values={"status": adj.status.value})
    db.session.commit()
    return adj


def adjust_cancel(adjustment_id):
    adj = db.session.get(StockAdjustment, adjustment_id)
    if not adj:
        raise NotFoundError("Fiche d'ajustement introuvable.", code="ADJUSTMENT_NOT_FOUND")
    if adj.status != AdjustmentStatus.DRAFT:
        raise ConflictError("Seule une fiche brouillon peut être annulée.", code="ADJUSTMENT_NOT_CANCELLABLE")
    adj.status = AdjustmentStatus.CANCELLED
    db.session.commit()
    return adj


def inventory_create(location_id):
    location = db.session.get(StockLocation, location_id)
    if not location:
        raise ValidationError(f"Emplacement introuvable : {location_id}", code="UNKNOWN_LOCATION")
    inv = StockInventory(reference=_next_ref("INV"), location_id=location_id)
    batches = StockBatch.query.filter_by(location_id=location_id, is_active=True).all()
    for batch in batches:
        inv.lines.append(StockInventoryLine(batch_id=batch.id, book_quantity=batch_qty(batch.id)))
    db.session.add(inv)
    audit("create", "stock", "StockInventory", inv.id, new_values={"reference": inv.reference})
    db.session.commit()
    return inv


def inventory_complete(inventory_id, lines_data):
    _lock_inventory(inventory_id)
    inv = db.session.get(StockInventory, inventory_id)
    if not inv:
        raise NotFoundError("Inventaire introuvable.", code="INVENTORY_NOT_FOUND")
    if inv.status != InventoryStatus.DRAFT:
        raise ConflictError("Statut d'inventaire non autorisé.", code="INVENTORY_NOT_COMPLETABLE")
    mapping = {line.batch_id: line for line in inv.lines}
    for entry in lines_data:
        line = mapping.get(entry["batch_id"])
        if not line:
            raise ValidationError(f"Lot inconnu : {entry['batch_id']}", code="UNKNOWN_INVENTORY_LOT")
        counted = Decimal(entry["counted_quantity"])
        if counted < 0:
            raise ValidationError("La quantité comptée doit être positive.", code="VALIDATION_ERROR")
        line.counted_quantity = counted
    inv.status = InventoryStatus.COMPLETE
    inv.counted_at = datetime.now(timezone.utc)
    db.session.commit()
    return inv


def inventory_validate(inventory_id):
    _lock_inventory(inventory_id)
    inv = db.session.get(StockInventory, inventory_id)
    if not inv:
        raise NotFoundError("Inventaire introuvable.", code="INVENTORY_NOT_FOUND")
    if inv.status != InventoryStatus.COMPLETE:
        raise ConflictError("L'inventaire doit être complet pour être validé.", code="INVENTORY_NOT_VALIDATABLE")
    for line in inv.lines:
        if line.counted_quantity is None:
            raise ValidationError(f"Quantité comptée manquante pour le lot {line.batch_id}.", code="INVALID_INVENTORY")
        book = Decimal(line.book_quantity or 0)
        counted = Decimal(line.counted_quantity or 0)
        variance = counted - book
        if variance > 0:
            _insert_movement(line.batch_id, StockMovementDirection.IN, StockMovementType.INVENTORY, variance, reference=inv.reference)
        elif variance < 0:
            _apply_out_guarded(line.batch_id, abs(variance), StockMovementType.INVENTORY, reference=inv.reference)
    inv.status = InventoryStatus.VALIDATED
    inv.validated_by = _current_user_id()
    audit("validate", "stock", "StockInventory", inv.id, new_values={"status": inv.status.value})
    db.session.commit()
    return inv


def fefo_lots(material_id):
    batches = (
        StockBatch.query
        .filter(StockBatch.material_id == material_id, StockBatch.is_active.is_(True), StockBatch.blocked.is_(False))
        .order_by(StockBatch.expiry_date.asc().nullslast())
        .all()
    )
    return [(b, batch_qty(b.id)) for b in batches]


def product_fefo_lots(product_id):
    """Lots de produits finis disponibles (non bloqués), triés FEFO."""
    batches = (
        StockBatch.query
        .filter(StockBatch.product_id == product_id, StockBatch.is_active.is_(True), StockBatch.blocked.is_(False))
        .order_by(StockBatch.expiry_date.asc().nullslast())
        .all()
    )
    return [(b, batch_qty(b.id)) for b in batches]


def reserve_product_for_order(order):
    """Réserve le stock (mouvement RESERVATION OUT) par lot FEFO pour chaque ligne.

    La réservation bloque physiquement le stock disponible ; elle est libérée
    soit à l'expédition (ship_product_for_delivery), soit à l'annulation
    (release_reservation_for_order).
    """
    for item in order.items:
        remaining = Decimal(item.quantity)
        if remaining <= 0:
            continue
        lots = product_fefo_lots(item.product_id)
        if not lots:
            raise ConflictError(
                f"Aucun lot disponible pour le produit {item.product_id}.",
                code="INSUFFICIENT_STOCK",
            )
        for batch, available in lots:
            if remaining <= 0:
                break
            take = min(remaining, Decimal(available))
            if take <= 0:
                continue
            _lock_batch(batch.id)
            if batch.blocked:
                raise ConflictError(
                    f"Impossible de réserver le lot {batch.id} : il est bloqué.",
                    code="BATCH_BLOCKED",
                )
            if batch_qty(batch.id) < take:
                raise ConflictError(f"Stock insuffisant pour le produit {item.product_id}.", code="INSUFFICIENT_STOCK")
            _insert_movement(
                batch.id, StockMovementDirection.OUT, StockMovementType.RESERVATION,
                take, reference=order.reference,
            )
            remaining -= take
        if remaining > 0:
            raise ConflictError(f"Stock insuffisant pour le produit {item.product_id}.", code="INSUFFICIENT_STOCK")
    db.session.flush()
    audit("reserve", "stock", "SalesOrder", order.id, new_values={"reference": order.reference})


def release_reservation_for_order(order):
    """Libère la réservation (mouvement RESERVATION IN) pour une commande annulée."""
    movements = StockMovement.query.filter_by(
        movement_type=StockMovementType.RESERVATION,
        reference=order.reference,
        direction=StockMovementDirection.OUT,
    ).all()
    for m in movements:
        _insert_movement(
            m.batch_id, StockMovementDirection.IN, StockMovementType.RESERVATION,
            m.quantity, reference=order.reference, notes="annulation",
        )
    db.session.flush()
    audit("release_reservation", "stock", "SalesOrder", order.id, new_values={"reference": order.reference})


def ship_product_for_delivery(delivery):
    """Sortie de stock réelle (mouvement SALE OUT) à l'expédition + libération de la réservation."""
    for item in delivery.items:
        so_item = item.sales_order_item
        if so_item is None:
            continue
        qty = Decimal(item.quantity)
        if qty <= 0:
            continue
        lots = product_fefo_lots(so_item.product_id)
        if not lots:
            raise ConflictError(
                f"Aucun lot disponible pour le produit {so_item.product_id}.",
                code="INSUFFICIENT_STOCK",
            )
        remaining = qty
        for batch, available in lots:
            if remaining <= 0:
                break
            take = min(remaining, Decimal(available))
            if take <= 0:
                continue
            _lock_batch(batch.id)
            if batch.blocked:
                raise ConflictError(f"Impossible d'expédier le lot {batch.id} : il est bloqué.", code="BATCH_BLOCKED")
            if batch_qty(batch.id) < take:
                raise ConflictError(f"Stock insuffisant pour le produit {so_item.product_id}.", code="INSUFFICIENT_STOCK")
            _insert_movement(
                batch.id, StockMovementDirection.OUT, StockMovementType.SALE,
                take, reference=delivery.reference,
            )
            remaining -= take
        if remaining > 0:
            raise ConflictError(f"Stock insuffisant pour le produit {so_item.product_id}.", code="INSUFFICIENT_STOCK")
    if delivery.sales_order is not None:
        release_reservation_for_order(delivery.sales_order)
    db.session.flush()
    audit("ship", "stock", "Delivery", delivery.id, new_values={"reference": delivery.reference})


def block_batch(batch_id, reason=None, user_id=None):
    """Bloque un lot (utilise par le controle qualite et la tracabilite cascade)."""
    batch = db.session.get(StockBatch, batch_id)
    if not batch:
        raise NotFoundError(f"Lot introuvable : {batch_id}", code="BATCH_NOT_FOUND")
    if batch.blocked:
        return batch
    batch.blocked = True
    db.session.add(batch)
    audit(
        "block", "stock", "StockBatch", batch.id,
        new_values={"reason": reason, "user_id": user_id},
    )
    db.session.commit()
    return batch


def release_batch(batch_id, reason=None, user_id=None):
    """Libere un lot precedemment bloque."""
    batch = db.session.get(StockBatch, batch_id)
    if not batch:
        raise NotFoundError(f"Lot introuvable : {batch_id}", code="BATCH_NOT_FOUND")
    if not batch.blocked:
        return batch
    batch.blocked = False
    db.session.add(batch)
    audit(
        "release", "stock", "StockBatch", batch.id,
        new_values={"reason": reason, "user_id": user_id},
    )
    db.session.commit()
    return batch


def _current_user_id():
    try:
        from flask_jwt_extended import get_jwt_identity
        identity = get_jwt_identity()
        return int(identity) if identity else None
    except RuntimeError:
        return None