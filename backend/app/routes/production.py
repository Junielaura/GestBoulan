from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.permissions.rbac import require_permission
from app.schemas.production import (
    ConsumeSchema, LossCreateSchema, ProduceSchema, ProductionOrderCreateSchema,
    ProductionOrderUpdateSchema, WorkCenterCreateSchema, WorkCenterUpdateSchema,
)
from app.services import production_service


def _parse_int(name, default, minimum, maximum):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"Parametre {name} invalide.", code="INVALID_QUERY_PARAM")
    if value < minimum or value > maximum:
        raise ValidationError(f"Parametre {name} hors bornes.", code="INVALID_QUERY_PARAM")
    return value


def _page_params(limit_default=20):
    page = _parse_int("page", 1, 1, 1_000_000)
    limit = _parse_int("limit", limit_default, 1, 100)
    return page, limit


def build_production_blueprint():
    bp = Blueprint("production", __name__, url_prefix="/production")

    @bp.get("/orders", endpoint="list_orders")
    @require_permission("production.read")
    def _list_orders():
        page, limit = _page_params()
        status = request.args.get("status")
        work_center_id = _parse_int("work_center_id", None, 1, 10**9)
        search = request.args.get("search")
        out = production_service.list_orders(page, limit, status=status, work_center_id=work_center_id, search=search)
        return jsonify(out), 200

    @bp.post("/orders", endpoint="create_order")
    @require_permission("production.create")
    def _create_order():
        data = ProductionOrderCreateSchema().load(request.get_json(silent=True) or {})
        order = production_service.create_production_order(data)
        return jsonify(production_service.get_order(order.id)), 201

    @bp.get("/orders/<int:order_id>", endpoint="get_order")
    @require_permission("production.read")
    def _get_order(order_id):
        return jsonify(production_service.get_order(order_id)), 200

    @bp.put("/orders/<int:order_id>", endpoint="update_order")
    @require_permission("production.update")
    def _update_order(order_id):
        data = ProductionOrderUpdateSchema().load(request.get_json(silent=True) or {})
        order = production_service.update_production_order(order_id, data)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/plan", endpoint="plan_order")
    @require_permission("production.plan")
    def _plan_order(order_id):
        data = WorkCenterUpdateSchema().load(request.get_json(silent=True) or {}) if request.get_json(silent=True) else {}
        order = production_service.plan_order(order_id, data or None)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/validate", endpoint="validate_order")
    @require_permission("production.validate")
    def _validate_order(order_id):
        order = production_service.validate_order(order_id)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/prepare", endpoint="prepare_order")
    @require_permission("production.start")
    def _prepare_order(order_id):
        order = production_service.prepare_order(order_id)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/start", endpoint="start_order")
    @require_permission("production.start")
    def _start_order(order_id):
        order = production_service.start_order(order_id)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/consume", endpoint="consume")
    @require_permission("production.start")
    def _consume(order_id):
        data = ConsumeSchema().load(request.get_json(silent=True) or {})
        order = production_service.consume(order_id, data["items"])
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/produce", endpoint="produce")
    @require_permission("production.complete")
    def _produce(order_id):
        data = ProduceSchema().load(request.get_json(silent=True) or {})
        order = production_service.produce(order_id, data["items"])
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/to-quality", endpoint="to_quality")
    @require_permission("production.complete")
    def _to_quality(order_id):
        order = production_service.to_quality_order(order_id)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/complete", endpoint="complete_order")
    @require_permission("production.complete")
    def _complete_order(order_id):
        data = request.get_json(silent=True) or {}
        order = production_service.complete_order(order_id, data or None)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/losses", endpoint="add_loss")
    @require_permission("production.complete")
    def _add_loss(order_id):
        data = LossCreateSchema().load(request.get_json(silent=True) or {})
        order = production_service.add_loss(order_id, data)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/release", endpoint="release_order")
    @require_permission("production.validate")
    def _release_order(order_id):
        order = production_service.release_order(order_id)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.post("/orders/<int:order_id>/cancel", endpoint="cancel_order")
    @require_permission("production.cancel")
    def _cancel_order(order_id):
        order = production_service.cancel_order(order_id)
        return jsonify(production_service.get_order(order.id)), 200

    @bp.get("/planning", endpoint="planning")
    @require_permission("production.read")
    def _planning():
        window = request.args.get("window", "today")
        work_center_id = _parse_int("work_center_id", None, 1, 10**9)
        return jsonify({"planning": production_service.planning(window=window, work_center_id=work_center_id)}), 200

    @bp.get("/alerts", endpoint="alerts")
    @require_permission("production.read")
    def _alerts():
        window = request.args.get("window", "today")
        work_center_id = _parse_int("work_center_id", None, 1, 10**9)
        return jsonify({"alerts": production_service.alerts(window=window, work_center_id=work_center_id)}), 200

    @bp.get("/work-centers", endpoint="list_wc")
    @require_permission("production.read")
    def _list_wc():
        return jsonify({"work_centers": production_service.list_work_centers()}), 200

    @bp.post("/work-centers", endpoint="create_wc")
    @require_permission("production.create")
    def _create_wc():
        data = WorkCenterCreateSchema().load(request.get_json(silent=True) or {})
        wc = production_service.create_work_center(data)
        return jsonify(wc.to_dict()), 201

    @bp.get("/work-centers/<int:wc_id>", endpoint="get_wc")
    @require_permission("production.read")
    def _get_wc(wc_id):
        return jsonify(production_service.get_work_center(wc_id).to_dict()), 200

    @bp.put("/work-centers/<int:wc_id>", endpoint="update_wc")
    @require_permission("production.update")
    def _update_wc(wc_id):
        data = WorkCenterUpdateSchema().load(request.get_json(silent=True) or {})
        wc = production_service.update_work_center(wc_id, data)
        return jsonify(wc.to_dict()), 200

    return bp
