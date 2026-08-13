from decimal import Decimal

from app.errors.exceptions import (
    NotFoundError, ValidationError,
)
from app.extensions import db
from app.models.production import (
    ProductionConsumption, ProductionOrder, ProductionOutput,
)
from app.models.stock import StockBatch
from app.utils.audit import audit


def _get_batch_or_404(batch_id):
    batch = db.session.get(StockBatch, batch_id)
    if not batch:
        raise NotFoundError("Lot introuvable.", code="BATCH_NOT_FOUND")
    return batch


def _supplier_dict(batch):
    return batch.supplier.to_dict() if batch.supplier else None


def _upstream(batch_id, depth, max_depth, visited):
    if depth > max_depth:
        raise ValidationError(
            "Profondeur de traçabilité amont dépassée.", code="TRACE_DEPTH_EXCEEDED"
        )
    visited.add(batch_id)
    batch = _get_batch_or_404(batch_id)

    outputs = ProductionOutput.query.filter_by(batch_id=batch_id).all()
    order_ids = {o.production_order_id for o in outputs}
    production_orders = [
        db.session.get(ProductionOrder, o.production_order_id).to_dict() for o in outputs
    ]

    components = []
    for order_id in order_ids:
        consumptions = ProductionConsumption.query.filter_by(
            production_order_id=order_id
        ).all()
        for cons in consumptions:
            input_batch = db.session.get(StockBatch, cons.batch_id)
            if input_batch is None:
                continue
            sub = None
            if input_batch.is_finished and input_batch.id not in visited:
                sub = _upstream(input_batch.id, depth + 1, max_depth, visited)
            components.append({
                "batch": input_batch.to_dict(),
                "quantity_used": float(cons.qty),
                "production_order_id": order_id,
                "supplier": _supplier_dict(input_batch),
                "upstream": sub,
            })

    return {
        "batch": batch.to_dict(),
        "production_orders": production_orders,
        "components": components,
    }


def upstream_trace(batch_id, max_depth=50):
    if max_depth is None or max_depth <= 0:
        max_depth = 50
    return _upstream(batch_id, 0, max_depth, set())


def _downstream(batch_id, depth, max_depth, visited):
    if depth > max_depth:
        raise ValidationError(
            "Profondeur de traçabilité aval dépassée.", code="TRACE_DEPTH_EXCEEDED"
        )
    visited.add(batch_id)
    batch = _get_batch_or_404(batch_id)

    consumptions = ProductionConsumption.query.filter_by(batch_id=batch_id).all()
    order_ids = {c.production_order_id for c in consumptions}

    used_in = []
    for order_id in order_ids:
        outputs = ProductionOutput.query.filter_by(production_order_id=order_id).all()
        for out in outputs:
            output_batch = db.session.get(StockBatch, out.batch_id)
            if output_batch is None:
                continue
            sub = None
            if output_batch.id not in visited:
                sub = _downstream(output_batch.id, depth + 1, max_depth, visited)
            used_in.append({
                "production_order": db.session.get(ProductionOrder, order_id).to_dict(),
                "output_batch": output_batch.to_dict(),
                "quantity_produced": float(out.qty),
                "downstream": sub,
            })

    return {
        "batch": batch.to_dict(),
        "used_in": used_in,
    }


def downstream_trace(batch_id, max_depth=50):
    if max_depth is None or max_depth <= 0:
        max_depth = 50
    return _downstream(batch_id, 0, max_depth, set())


def trace_by_order(order_id):
    order = db.session.get(ProductionOrder, order_id)
    if not order:
        raise NotFoundError("Ordre de fabrication introuvable.", code="PRODUCTION_ORDER_NOT_FOUND")

    consumptions = ProductionConsumption.query.filter_by(production_order_id=order.id).all()
    outputs = ProductionOutput.query.filter_by(production_order_id=order.id).all()

    inputs = [{
        "batch": db.session.get(StockBatch, c.batch_id).to_dict() if db.session.get(StockBatch, c.batch_id) else None,
        "batch_id": c.batch_id,
        "raw_material_id": c.raw_material_id,
        "quantity_used": float(c.qty),
    } for c in consumptions]

    out_list = [{
        "batch": db.session.get(StockBatch, o.batch_id).to_dict() if db.session.get(StockBatch, o.batch_id) else None,
        "batch_id": o.batch_id,
        "product_id": o.product_id,
        "quantity_produced": float(o.qty),
    } for o in outputs]

    return {
        "order": order.to_dict(),
        "inputs": inputs,
        "outputs": out_list,
    }


def _downstream_impact(batch_id, max_depth=50):
    result = []
    visited = set()
    queue = [(batch_id, 0)]
    while queue:
        bid, level = queue.pop(0)
        if bid in visited:
            continue
        if level > max_depth:
            raise ValidationError(
                "Profondeur de traçabilité dépassée.", code="TRACE_DEPTH_EXCEEDED"
            )
        visited.add(bid)
        batch = db.session.get(StockBatch, bid)
        if batch is None:
            continue
        if batch.is_finished:
            result.append({
                "batch_id": batch.id,
                "reference": batch.reference,
                "product_id": batch.product_id,
                "level": level,
            })
        consumptions = ProductionConsumption.query.filter_by(batch_id=bid).all()
        for c in consumptions:
            outs = ProductionOutput.query.filter_by(production_order_id=c.production_order_id).all()
            for o in outs:
                if o.batch_id not in visited:
                    queue.append((o.batch_id, level + 1))
    return result


def impact_of_blocked_batch(batch_id, apply=False, reason=None, user_id=None):
    _get_batch_or_404(batch_id)
    impacted = _downstream_impact(batch_id, max_depth=50)

    if apply:
        if not reason or not str(reason).strip():
            raise ValidationError("Un motif de blocage est requis.", code="INVALID_BLOCK_REASON")
        ids = {d["batch_id"] for d in impacted}
        ids.add(batch_id)
        for bid in ids:
            locked = db.session.query(StockBatch).filter_by(id=bid).with_for_update().first()
            if locked is None or locked.blocked:
                continue  # idempotent : lot déjà bloqué non ré-audité
            locked.blocked = True
            db.session.add(locked)
            audit(
                "traceability.block_cascade", "stock", "StockBatch", locked.id,
                new_values={"reason": reason, "source_batch_id": batch_id, "user_id": user_id},
            )
        db.session.commit()

    return {
        "batch_id": batch_id,
        "impacted": impacted,
        "applied": apply,
    }
