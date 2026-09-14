from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.extensions import db
from app.permissions.rbac import require_permission
from app.schemas.billing import (
    InvoiceItemSchema, InvoiceCreateSchema, InvoiceIssueSchema, InvoiceUpdateSchema,
    PaymentSchema, PaymentCreateSchema, PaymentMethodSchema, PaymentMethodCreateSchema,
    CreditNoteSchema, CreditNoteCreateSchema, LettrageCreateSchema,
)
from app.services import billing_service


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


def build_billing_blueprint():
    bp = Blueprint("billing", __name__, url_prefix="/billing")

    # --- Invoices ---
    @bp.get("/invoices", endpoint="list_invoices")
    @require_permission("invoice.read")
    def _list_invoices():
        page, limit = _page_params()
        search = request.args.get("search")
        invoice_type = request.args.get("invoice_type")
        status = request.args.get("status")
        result = billing_service.list_invoices(
            page=page, limit=limit, search=search,
            invoice_type=invoice_type, status=status,
        )
        return jsonify(result), 200

    @bp.post("/invoices", endpoint="create_invoice")
    @require_permission("invoice.create")
    def _create_invoice():
        schema = InvoiceCreateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        invoice = billing_service.create_invoice(data)
        return jsonify(invoice.to_dict()), 201

    @bp.get("/invoices/<int:invoice_id>", endpoint="get_invoice")
    @require_permission("invoice.read")
    def _get_invoice(invoice_id):
        invoice = billing_service.get_invoice(invoice_id)
        return jsonify(invoice.to_dict()), 200

    @bp.put("/invoices/<int:invoice_id>", endpoint="update_invoice")
    @require_permission("invoice.update")
    def _update_invoice(invoice_id):
        schema = InvoiceUpdateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        invoice = billing_service.update_invoice(invoice_id, data)
        return jsonify(invoice.to_dict()), 200

    @bp.post("/invoices/<int:invoice_id>/issue", endpoint="issue_invoice")
    @require_permission("invoice.issue")
    def _issue_invoice(invoice_id):
        invoice = billing_service.issue_invoice(invoice_id)
        return jsonify(invoice.to_dict()), 200

    @bp.post("/invoices/<int:invoice_id>/cancel", endpoint="cancel_invoice")
    @require_permission("invoice.cancel")
    def _cancel_invoice(invoice_id):
        invoice = billing_service.cancel_invoice(invoice_id)
        return jsonify(invoice.to_dict()), 200

    @bp.post("/invoices/<int:invoice_id>/pay", endpoint="record_payment")
    @require_permission("payment.create")
    def _record_payment(invoice_id):
        schema = PaymentCreateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        invoice = billing_service.record_payment(invoice_id, data)
        return jsonify(invoice.to_dict()), 200

    @bp.get("/invoices/overdue", endpoint="list_overdue")
    @require_permission("invoice.read")
    def _list_overdue():
        page, limit = _page_params()
        result = billing_service.list_overdue(page=page, limit=limit)
        return jsonify(result), 200

    @bp.get("/invoices/<int:invoice_id>/balance", endpoint="get_balance")
    @require_permission("invoice.read")
    def _get_balance(invoice_id):
        balance = billing_service.get_invoice_balance(invoice_id)
        return jsonify(balance), 200

    # --- Payments ---
    @bp.get("/payments", endpoint="list_payments")
    @require_permission("payment.read")
    def _list_payments():
        page, limit = _page_params()
        invoice_id = request.args.get("invoice_id", type=int)
        result = billing_service.list_payments(page=page, limit=limit, invoice_id=invoice_id)
        return jsonify(result), 200

    # --- Payment Methods ---
    @bp.get("/methods", endpoint="list_payment_methods")
    @require_permission("payment.read")
    def _list_payment_methods():
        from app.models.billing import PaymentMethod
        from app.extensions import db
        q = db.session.query(PaymentMethod).filter(PaymentMethod.is_active == True)
        items = [m.to_dict() for m in q.order_by(PaymentMethod.code.asc()).all()]
        return jsonify({"items": items, "total": len(items), "page": 1, "limit": len(items)}), 200

    @bp.post("/methods", endpoint="create_payment_method")
    @require_permission("payment.create")
    def _create_payment_method():
        from app.models.billing import PaymentMethod
        data = request.get_json(silent=True) or {}
        pm = PaymentMethod(code=data.get("code", ""), label=data.get("label", ""), is_active=data.get("is_active", True))
        db.session.add(pm)
        db.session.commit()
        return jsonify(pm.to_dict()), 201

    # --- Credit Notes ---
    @bp.get("/credit-notes", endpoint="list_credit_notes")
    @require_permission("credit_note.read")
    def _list_credit_notes():
        from app.models.billing import CreditNote
        page, limit = _page_params()
        q = db.session.query(CreditNote)
        total = q.count()
        items = [c.to_dict() for c in q.order_by(CreditNote.issue_date.desc()).limit(limit).offset((page - 1) * limit).all()]
        return jsonify({"items": items, "total": total, "page": page, "limit": limit}), 200

    @bp.post("/credit-notes", endpoint="create_credit_note")
    @require_permission("credit_note.create")
    def _create_credit_note():
        from app.models.billing import CreditNote
        from app.services.billing_service import create_credit_note as b_create
        data = request.get_json(silent=True) or {}
        credit_note = b_create(data["invoice_id"], data)
        return jsonify(credit_note.to_dict()), 201

    # --- Supplier Invoices ---
    @bp.post("/supplier-invoices", endpoint="create_supplier_invoice")
    @require_permission("invoice.create")
    def _create_supplier_invoice():
        data = request.get_json(silent=True) or {}
        supplier_id = data.get("supplier_id")
        invoice = billing_service.create_supplier_invoice(supplier_id, data)
        return jsonify(invoice.to_dict()), 201

    @bp.get("/lettrage-stats", endpoint="get_lettrage_stats")
    @require_permission("billing.read")
    def _get_lettrage_stats():
        result = billing_service.get_lettrage_stats()
        return jsonify({"items": [result], "total": 1, "page": 1, "limit": 1}), 200

    @bp.post("/lettrage", endpoint="create_lettrage")
    @require_permission("billing.read")
    def _create_lettrage():
        schema = LettrageCreateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        lettrage = billing_service.create_lettrage(data)
        return jsonify(lettrage.to_dict()), 201

    return bp