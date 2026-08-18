from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.permissions.rbac import require_permission
from app.schemas.sales import (
    CustomerCreateSchema, CustomerUpdateSchema,
    SalesOrderCreateSchema, SalesOrderUpdateSchema,
    DeliveryCreateSchema, DeliveryUpdateSchema,
)
from app.services import sales_service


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


def build_sales_blueprint():
    bp = Blueprint("sales", __name__, url_prefix="/sales")

    # --- Customers ---
    @bp.get("/customers", endpoint="list_customers")
    @require_permission("customer.read")
    def _list_customers():
        page, limit = _page_params()
        search = request.args.get("search")
        status = request.args.get("status")
        result = sales_service.list_customers(
            page=page, limit=limit, search=search, status=status,
        )
        return jsonify(result), 200

    @bp.post("/customers", endpoint="create_customer")
    @require_permission("customer.create")
    def _create_customer():
        schema = CustomerCreateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        result = sales_service.create_customer(data)
        return jsonify(result.to_dict()), 201

    @bp.get("/customers/<int:customer_id>", endpoint="get_customer")
    @require_permission("customer.read")
    def _get_customer(customer_id):
        result = sales_service.get_customer(customer_id)
        return jsonify(result.to_dict()), 200

    @bp.put("/customers/<int:customer_id>", endpoint="update_customer")
    @require_permission("customer.update")
    def _update_customer(customer_id):
        schema = CustomerUpdateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        result = sales_service.update_customer(customer_id, data)
        return jsonify(result.to_dict()), 200

    @bp.post("/customers/<int:customer_id>/reactivate", endpoint="reactivate_customer")
    @require_permission("customer.update")
    def _reactivate_customer(customer_id):
        result = sales_service.reactivate_customer(customer_id)
        return jsonify(result.to_dict()), 200

    @bp.delete("/customers/<int:customer_id>", endpoint="delete_customer")
    @require_permission("customer.delete")
    def _delete_customer(customer_id):
        result = sales_service.soft_delete_customer(customer_id)
        return jsonify(result.to_dict()), 200

    # --- Sales Orders ---
    @bp.get("/orders", endpoint="list_sales_orders")
    @require_permission("sales.read")
    def _list_sales_orders():
        page, limit = _page_params()
        search = request.args.get("search")
        status = request.args.get("status")
        customer_id = request.args.get("customer_id", type=int)
        result = sales_service.list_sales_orders(
            page=page, limit=limit, search=search, status=status,
            customer_id=customer_id,
        )
        return jsonify(result), 200

    @bp.post("/orders", endpoint="create_sales_order")
    @require_permission("sales.create")
    def _create_sales_order():
        schema = SalesOrderCreateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        result = sales_service.create_sales_order(data)
        return jsonify(result.to_dict()), 201

    @bp.get("/orders/<int:order_id>", endpoint="get_sales_order")
    @require_permission("sales.read")
    def _get_sales_order(order_id):
        result = sales_service.get_sales_order(order_id)
        return jsonify(result.to_dict()), 200

    @bp.put("/orders/<int:order_id>", endpoint="update_sales_order")
    @require_permission("sales.update")
    def _update_sales_order(order_id):
        schema = SalesOrderUpdateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        result = sales_service.update_sales_order(order_id, data)
        return jsonify(result.to_dict()), 200

    @bp.post("/orders/<int:order_id>/validate", endpoint="validate_sales_order")
    @require_permission("sales.validate")
    def _validate_sales_order(order_id):
        result = sales_service.validate_sales_order(order_id)
        return jsonify(result.to_dict()), 200

    @bp.post("/orders/<int:order_id>/reserve", endpoint="reserve_sales_order")
    @require_permission("sales.reserve")
    def _reserve_sales_order(order_id):
        result = sales_service.reserve_sales_order(order_id)
        return jsonify(result.to_dict()), 200

    @bp.post("/orders/<int:order_id>/prepare", endpoint="prepare_sales_order")
    @require_permission("sales.prepare")
    def _prepare_sales_order(order_id):
        result = sales_service.prepare_sales_order(order_id)
        return jsonify(result.to_dict()), 200

    @bp.post("/orders/<int:order_id>/ready", endpoint="mark_ready_sales_order")
    @require_permission("sales.prepare")
    def _mark_ready_sales_order(order_id):
        result = sales_service.mark_ready_sales_order(order_id)
        return jsonify(result.to_dict()), 200

    @bp.post("/orders/<int:order_id>/ship", endpoint="ship_sales_order")
    @require_permission("sales.ship")
    def _ship_sales_order(order_id):
        result = sales_service.ship_sales_order(order_id)
        return jsonify(result.to_dict()), 200

    @bp.post("/orders/<int:order_id>/cancel", endpoint="cancel_sales_order")
    @require_permission("sales.cancel")
    def _cancel_sales_order(order_id):
        result = sales_service.cancel_sales_order(order_id)
        return jsonify(result.to_dict()), 200

    @bp.get("/orders/<int:order_id>/deliveries", endpoint="list_order_deliveries")
    @require_permission("delivery.read")
    def _list_order_deliveries(order_id):
        result = sales_service.list_order_deliveries(order_id)
        return jsonify(result), 200

    # --- Deliveries ---
    @bp.get("/deliveries", endpoint="list_deliveries")
    @require_permission("delivery.read")
    def _list_deliveries():
        page, limit = _page_params()
        search = request.args.get("search")
        status = request.args.get("status")
        customer_id = request.args.get("customer_id", type=int)
        result = sales_service.list_deliveries(
            page=page, limit=limit, search=search, status=status,
            customer_id=customer_id,
        )
        return jsonify(result), 200

    @bp.post("/deliveries", endpoint="create_delivery")
    @require_permission("delivery.create")
    def _create_delivery():
        schema = DeliveryCreateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        result = sales_service.create_delivery(data)
        return jsonify(result.to_dict()), 201

    @bp.get("/deliveries/<int:delivery_id>", endpoint="get_delivery")
    @require_permission("delivery.read")
    def _get_delivery(delivery_id):
        result = sales_service.get_delivery(delivery_id)
        return jsonify(result.to_dict()), 200

    @bp.put("/deliveries/<int:delivery_id>", endpoint="update_delivery")
    @require_permission("delivery.update")
    def _update_delivery(delivery_id):
        schema = DeliveryUpdateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        result = sales_service.update_delivery(delivery_id, data)
        return jsonify(result.to_dict()), 200

    @bp.post("/deliveries/<int:delivery_id>/prepare", endpoint="prepare_delivery")
    @require_permission("delivery.prepare")
    def _prepare_delivery(delivery_id):
        result = sales_service.prepare_delivery(delivery_id)
        return jsonify(result.to_dict()), 200

    @bp.post("/deliveries/<int:delivery_id>/ship", endpoint="ship_delivery")
    @require_permission("delivery.ship")
    def _ship_delivery(delivery_id):
        result = sales_service.ship_delivery(delivery_id)
        return jsonify(result.to_dict()), 200

    @bp.post("/deliveries/<int:delivery_id>/cancel", endpoint="cancel_delivery")
    @require_permission("delivery.cancel")
    def _cancel_delivery(delivery_id):
        result = sales_service.cancel_delivery(delivery_id)
        return jsonify(result.to_dict()), 200

    return bp