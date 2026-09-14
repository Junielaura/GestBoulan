from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.models.purchasing import PurchaseOrderStatus
from app.permissions.rbac import require_permission
from app.services import purchasing_service


def _parse_int(name, default, minimum, maximum):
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


def _parse_active():
    raw = request.args.get("is_active")
    if raw is None:
        return None
    return raw.lower() in ("1", "true", "yes")


def _parse_po_status():
    raw = request.args.get("status")
    if raw is None:
        return None
    try:
        return PurchaseOrderStatus(raw)
    except ValueError:
        allowed = ", ".join(s.value for s in PurchaseOrderStatus)
        raise ValidationError(
            f"Statut invalide. Valeurs autorisées : {allowed}.",
            code="INVALID_QUERY_PARAM",
        )


def _page_params(maximum=1_000_000, page_default=1, limit_default=20):
    page = _parse_int("page", page_default, 1, maximum)
    limit = _parse_int("limit", limit_default, 1, 100)
    return page, limit


def build_suppliers_blueprint():
    bp = Blueprint("suppliers", __name__, url_prefix="/suppliers")

    @bp.get("", endpoint="list")
    @require_permission("supplier.read")
    def _list():
        page, limit = _page_params()
        search = request.args.get("search")
        active = _parse_active()
        return jsonify(purchasing_service.list_suppliers(page, limit, search, active)), 200

    @bp.post("", endpoint="create")
    @require_permission("supplier.create")
    def _create():
        obj = purchasing_service.create_supplier(request.get_json(silent=True) or {})
        return jsonify(obj.to_dict()), 201

    @bp.get("/<int:supplier_id>", endpoint="get")
    @require_permission("supplier.read")
    def _get(supplier_id):
        return jsonify(purchasing_service.get_supplier(supplier_id).to_dict()), 200

    @bp.put("/<int:supplier_id>", endpoint="update")
    @require_permission("supplier.update")
    def _update(supplier_id):
        obj = purchasing_service.update_supplier(supplier_id, request.get_json(silent=True) or {})
        return jsonify(obj.to_dict()), 200

    @bp.delete("/<int:supplier_id>", endpoint="delete")
    @require_permission("supplier.delete")
    def _delete(supplier_id):
        obj = purchasing_service.soft_delete_supplier(supplier_id)
        return jsonify(obj.to_dict()), 200

    @bp.post("/<int:supplier_id>/reactivate", endpoint="reactivate")
    @require_permission("supplier.update")
    def _reactivate(supplier_id):
        obj = purchasing_service.reactivate_supplier(supplier_id)
        return jsonify(obj.to_dict()), 200

    return bp


def build_purchase_orders_blueprint():
    bp = Blueprint("purchase-orders", __name__, url_prefix="/purchase-orders")

    @bp.get("", endpoint="list")
    @require_permission("purchase.read")
    def _list():
        page, limit = _page_params(limit_default=20)
        status = _parse_po_status()
        supplier_id = request.args.get("supplier_id", type=int)
        search = request.args.get("search")
        return jsonify(
            purchasing_service.list_purchase_orders(page, limit, status, supplier_id, search)
        ), 200

    @bp.post("", endpoint="create")
    @require_permission("purchase.create")
    def _create():
        obj = purchasing_service.create_purchase_order(request.get_json(silent=True) or {})
        return jsonify(obj.to_dict()), 201

    @bp.get("/<int:po_id>", endpoint="get")
    @require_permission("purchase.read")
    def _get(po_id):
        obj = purchasing_service.get_purchase_order(po_id)
        return jsonify({"purchase_order": obj.to_dict(), "items": [i.to_dict() for i in obj.items]}), 200

    @bp.put("/<int:po_id>", endpoint="update")
    @require_permission("purchase.update")
    def _update(po_id):
        obj = purchasing_service.update_purchase_order(po_id, request.get_json(silent=True) or {})
        return jsonify(obj.to_dict()), 200

    @bp.post("/<int:po_id>/send", endpoint="send")
    @require_permission("purchase.validate")
    def _send(po_id):
        obj = purchasing_service.send_purchase_order(po_id)
        return jsonify(obj.to_dict()), 200

    @bp.post("/<int:po_id>/cancel", endpoint="cancel")
    @require_permission("purchase.update")
    def _cancel(po_id):
        obj = purchasing_service.cancel_purchase_order(po_id)
        return jsonify(obj.to_dict()), 200

    return bp


def build_goods_receipts_blueprint():
    bp = Blueprint("goods-receipts", __name__, url_prefix="/goods-receipts")

    @bp.get("", endpoint="list")
    @require_permission("receipt.read")
    def _list():
        page, limit = _page_params(limit_default=20)
        purchase_order_id = request.args.get("purchase_order_id", type=int)
        search = request.args.get("search")
        return jsonify(
            purchasing_service.list_goods_receipts(page, limit, purchase_order_id, search)
        ), 200

    @bp.post("", endpoint="create")
    @require_permission("receipt.create")
    def _create():
        obj = purchasing_service.create_goods_receipt(request.get_json(silent=True) or {})
        return jsonify(obj.to_dict()), 201

    @bp.get("/<int:receipt_id>", endpoint="get")
    @require_permission("receipt.read")
    def _get(receipt_id):
        obj = purchasing_service.get_goods_receipt(receipt_id)
        return jsonify(
            {"goods_receipt": obj.to_dict(), "items": [i.to_dict() for i in obj.items]}
        ), 200

    @bp.put("/<int:receipt_id>", endpoint="update")
    @require_permission("receipt.update")
    def _update(receipt_id):
        obj = purchasing_service.update_goods_receipt(receipt_id, request.get_json(silent=True) or {})
        return jsonify(obj.to_dict()), 200

    @bp.delete("/<int:receipt_id>", endpoint="cancel")
    @require_permission("receipt.cancel")
    def _cancel(receipt_id):
        obj = purchasing_service.cancel_goods_receipt(receipt_id)
        return jsonify(obj.to_dict()), 200

    return bp


def make_blueprints():
    return (
        build_suppliers_blueprint(),
        build_purchase_orders_blueprint(),
        build_goods_receipts_blueprint(),
    )