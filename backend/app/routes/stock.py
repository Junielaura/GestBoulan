from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.extensions import db
from app.models.reference import RawMaterial
from app.models.stock import StockAdjustment, StockBatch, StockInventory, StockLocation, StockMovement
from app.permissions.rbac import require_permission
from app.schemas.stock import (
    AdjustmentCreateSchema, BatchCreateSchema, InventoryCompleteSchema,
    InventoryCreateSchema, LocationCreateSchema,
)
from app.services import stock_service


def _parse_int(name, default=1, minimum=1, maximum=1_000_000):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"Paramètre {name} invalide.", code="INVALID_QUERY_PARAM")
    if value < minimum or value > maximum:
        raise ValidationError(f"Paramètre {name} hors bornes.", code="INVALID_QUERY_PARAM")
    return value


def _parse_limit():
    return _parse_int("limit", 20, 1, 100)


def build_stock_blueprint():
    bp = Blueprint("stock", __name__, url_prefix="/stock")

    # -- Emplacements
    @bp.get("/locations", endpoint="locations_list")
    @require_permission("stock.read")
    def locations_list():
        items = StockLocation.query.order_by(StockLocation.id).all()
        return jsonify({"items": [x.to_dict() for x in items]}), 200

    @bp.post("/locations", endpoint="locations_create")
    @require_permission("stock.location")
    def locations_create():
        data = LocationCreateSchema().load(request.get_json(silent=True) or {})
        loc = StockLocation(**data)
        db.session.add(loc)
        db.session.commit()
        return jsonify(loc.to_dict()), 201

    # -- Lots
    @bp.get("/batches", endpoint="batches_list")
    @require_permission("stock.read")
    def batches_list():
        q = StockBatch.query
        material_id = request.args.get("material_id", type=int)
        location_id = request.args.get("location_id", type=int)
        search = request.args.get("search")
        if material_id:
            q = q.filter_by(material_id=material_id)
        if location_id:
            q = q.filter_by(location_id=location_id)
        if search:
            q = q.filter(StockBatch.reference.ilike(f"%{search}%"))
        page = _parse_int("page")
        limit = _parse_limit()
        total = q.count()
        items = q.order_by(StockBatch.id.desc()).offset((page - 1) * limit).limit(limit).all()
        return jsonify({
            "items": [{**b.to_dict(), "quantity": float(stock_service.batch_qty(b.id))} for b in items],
            "page": page, "limit": limit, "total": total,
        }), 200

    @bp.post("/batches", endpoint="batches_create")
    @require_permission("stock.movement")
    def batches_create():
        data = BatchCreateSchema().load(request.get_json(silent=True) or {})
        batch = stock_service.create_batch(
            data["material_id"], data["location_id"],
            expiry_date=data.get("expiry_date"), external_reference=data.get("external_reference"),
            supplier_id=data.get("supplier_id"),
        )
        return jsonify(batch.to_dict()), 201

    @bp.get("/batches/<int:batch_id>/movements", endpoint="batch_movements")
    @require_permission("stock.read")
    def batch_movements(batch_id):
        if not db.session.get(StockBatch, batch_id):
            raise ValidationError("Lot introuvable.", code="BATCH_NOT_FOUND")
        mvts = StockMovement.query.filter_by(batch_id=batch_id).order_by(StockMovement.id).all()
        return jsonify({"items": [m.to_dict() for m in mvts]}), 200

    # -- Soldes par matière
    @bp.get("/materials", endpoint="materials_stock")
    @require_permission("stock.read")
    def materials_stock():
        q = RawMaterial.query
        search = request.args.get("search")
        location_id = request.args.get("location_id", type=int)
        if search:
            q = q.filter(RawMaterial.label.ilike(f"%{search}%"))
        page = _parse_int("page")
        limit = _parse_limit()
        total = q.count()
        materials = q.order_by(RawMaterial.id).offset((page - 1) * limit).limit(limit).all()
        return jsonify({
            "items": [{
                "id": m.id, "reference": m.reference, "label": m.label,
                "quantity": float(stock_service.material_stock(m.id, location_id)),
            } for m in materials],
            "page": page, "limit": limit, "total": total,
        }), 200

    # -- Ajustements
    @bp.get("/adjustments", endpoint="adjustments_list")
    @require_permission("stock.read")
    def adjustments_list():
        items = StockAdjustment.query.order_by(StockAdjustment.id.desc()).all()
        return jsonify({"items": [a.to_dict() for a in items]}), 200

    @bp.post("/adjustments", endpoint="adjustments_create")
    @require_permission("stock.adjust")
    def adjustments_create():
        data = AdjustmentCreateSchema().load(request.get_json(silent=True) or {})
        adj = stock_service.adjust_create(data)
        return jsonify(adj.to_dict()), 201

    @bp.post("/adjustments/<int:adjustment_id>/validate", endpoint="adjustments_validate")
    @require_permission("stock.adjust")
    def adjustments_validate(adjustment_id):
        adj = stock_service.adjust_validate(adjustment_id)
        return jsonify(adj.to_dict()), 200

    @bp.post("/adjustments/<int:adjustment_id>/cancel", endpoint="adjustments_cancel")
    @require_permission("stock.adjust")
    def adjustments_cancel(adjustment_id):
        adj = stock_service.adjust_cancel(adjustment_id)
        return jsonify(adj.to_dict()), 200

    # -- Inventaires
    @bp.get("/inventories", endpoint="inventories_list")
    @require_permission("stock.read")
    def inventories_list():
        items = StockInventory.query.order_by(StockInventory.id.desc()).all()
        return jsonify({"items": [i.to_dict() for i in items]}), 200

    @bp.post("/inventories", endpoint="inventories_create")
    @require_permission("stock.inventory")
    def inventories_create():
        data = InventoryCreateSchema().load(request.get_json(silent=True) or {})
        inv = stock_service.inventory_create(data["location_id"])
        return jsonify(inv.to_dict()), 201

    @bp.post("/inventories/<int:inventory_id>/complete", endpoint="inventories_complete")
    @require_permission("stock.inventory")
    def inventories_complete(inventory_id):
        data = InventoryCompleteSchema().load(request.get_json(silent=True) or {})
        inv = stock_service.inventory_complete(inventory_id, data["lines"])
        return jsonify(inv.to_dict()), 200

    @bp.post("/inventories/<int:inventory_id>/validate", endpoint="inventories_validate")
    @require_permission("stock.inventory")
    def inventories_validate(inventory_id):
        inv = stock_service.inventory_validate(inventory_id)
        return jsonify(inv.to_dict()), 200

    @bp.get("/movements", endpoint="movements_list")
    @require_permission("stock.read")
    def movements_list():
        q = StockMovement.query
        batch_id = request.args.get("batch_id", type=int)
        date_from = request.args.get("date_from")
        date_to = request.args.get("date_to")
        movement_type = request.args.get("type")
        if batch_id:
            q = q.filter_by(batch_id=batch_id)
        if date_from:
            q = q.filter(StockMovement.created_at >= date_from)
        if date_to:
            q = q.filter(StockMovement.created_at <= date_to)
        if movement_type:
            q = q.filter_by(movement_type=movement_type)
        page = _parse_int("page")
        limit = _parse_limit()
        total = q.count()
        items = q.order_by(StockMovement.id.desc()).offset((page - 1) * limit).limit(limit).all()
        return jsonify({
            "items": [m.to_dict() for m in items],
            "page": page, "limit": limit, "total": total,
        }), 200

    return bp