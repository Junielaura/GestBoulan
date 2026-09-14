from datetime import datetime, timezone

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.purchasing import (
    GoodsReceipt, GoodsReceiptItem, GoodsReceiptStatus,
    PurchaseOrder, PurchaseOrderItem, PurchaseOrderStatus, Supplier,
)
from app.models.reference import RawMaterial
from app.schemas.purchasing import (
    GoodsReceiptCreateSchema, PurchaseOrderCreateSchema, PurchaseOrderUpdateSchema,
    SupplierCreateSchema, SupplierUpdateSchema,
)
from app.services import stock_service
from app.utils.audit import audit

SUPPLIER_UNIQUE = "code"


# ---------------------------------------------------------------------------
# Fournisseurs
# ---------------------------------------------------------------------------

def list_suppliers(page=1, limit=20, search=None, active=None):
    query = Supplier.query
    if search:
        query = query.filter(
            db.or_(Supplier.name.ilike(f"%{search}%"), Supplier.code.ilike(f"%{search}%"))
        )
    if active is not None:
        query = query.filter(Supplier.is_active == active)
    else:
        query = query.filter(Supplier.is_active == True)
    total = query.count()
    items = query.order_by(Supplier.id.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"items": [s.to_dict() for s in items], "page": page, "limit": limit, "total": total}


def get_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        raise NotFoundError("Fournisseur introuvable.", code="SUPPLIER_NOT_FOUND")
    return supplier


def create_supplier(data):
    validated = SupplierCreateSchema().load(data)
    _guard_unique_supplier(validated.get(SUPPLIER_UNIQUE))
    supplier = Supplier(**validated)
    db.session.add(supplier)
    audit("create", "suppliers", "Supplier", supplier.id, new_values={"code": supplier.code})
    db.session.commit()
    return supplier


def update_supplier(supplier_id, data):
    supplier = get_supplier(supplier_id)
    validated = SupplierUpdateSchema().load(data)
    if SUPPLIER_UNIQUE in validated and validated[SUPPLIER_UNIQUE] != supplier.code:
        _guard_unique_supplier(validated[SUPPLIER_UNIQUE], exclude_id=supplier.id)
    if "version" in validated:
        incoming_version = validated.get("version")
        if incoming_version is not None and int(incoming_version) != (supplier.version or 1):
            raise ConflictError(
                "Cette fiche a été modifiée par un autre utilisateur. Rechargez et réessayez.",
                code="STALE_VERSION",
            )
    if "is_active" not in validated and not supplier.is_active:
        raise ValidationError("Un fournisseur désactivé ne peut être modifié.", code="SUPPLIER_DISABLED")
    for key, value in validated.items():
        if key not in ("version",):
            setattr(supplier, key, value)
    if "is_active" in validated and not validated["is_active"]:
        supplier.deactivated_at = datetime.now(timezone.utc)
    if "is_active" in validated and validated["is_active"] and supplier.deactivated_at:
        supplier.deactivated_at = None
    supplier.bump_version()
    audit("update", "suppliers", "Supplier", supplier.id, new_values={"code": supplier.code})
    db.session.commit()
    return supplier


def soft_delete_supplier(supplier_id):
    supplier = get_supplier(supplier_id)
    supplier.soft_delete()
    audit("delete", "suppliers", "Supplier", supplier.id, new_values={"code": supplier.code})
    db.session.commit()
    return supplier


def reactivate_supplier(supplier_id):
    supplier = get_supplier(supplier_id)
    supplier.reactivate()
    audit("reactivate", "suppliers", "Supplier", supplier.id)
    db.session.commit()
    return supplier


def _guard_unique_supplier(code, exclude_id=None):
    if not code:
        return
    query = Supplier.query.filter(Supplier.code == code)
    if exclude_id is not None:
        query = query.filter(Supplier.id != exclude_id)
    if query.first():
        raise ConflictError("Fournisseur déjà existant.", code="DUPLICATE_SUPPLIER")


# ---------------------------------------------------------------------------
# Commandes d'achat
# ---------------------------------------------------------------------------

def list_purchase_orders(page=1, limit=20, status=None, supplier_id=None, search=None):
    query = PurchaseOrder.query
    if status:
        query = query.filter(PurchaseOrder.status == status)
    if supplier_id is not None:
        query = query.filter(PurchaseOrder.supplier_id == supplier_id)
    if search:
        query = query.filter(PurchaseOrder.reference.ilike(f"%{search}%"))
    total = query.count()
    items = query.order_by(PurchaseOrder.id.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"items": [po.to_dict() for po in items], "page": page, "limit": limit, "total": total}


def get_purchase_order(po_id):
    po = db.session.get(PurchaseOrder, po_id)
    if not po:
        raise NotFoundError("Commande d'achat introuvable.", code="PURCHASE_ORDER_NOT_FOUND")
    return po


def create_purchase_order(data):
    validated = PurchaseOrderCreateSchema().load(data)
    _validate_supplier(validated["supplier_id"])
    items = validated.pop("items")
    po = PurchaseOrder(reference=_next_po_reference(), **validated)
    _attach_items(po, items)
    db.session.add(po)
    audit("create", "purchase-orders", "PurchaseOrder", po.id, new_values={"reference": po.reference})
    db.session.commit()
    return po


def update_purchase_order(po_id, data):
    po = get_purchase_order(po_id)
    if po.status != PurchaseOrderStatus.DRAFT:
        raise ConflictError(
            "Seules les commandes à l'état brouillon peuvent être modifiées.",
            code="ORDER_NOT_DRAFT",
        )
    validated = PurchaseOrderUpdateSchema().load(data)
    if "supplier_id" in validated:
        _validate_supplier(validated["supplier_id"])
    items_raw = validated.pop("items", None)
    for key, value in validated.items():
        setattr(po, key, value)
    if items_raw is not None:
        _replace_items(po, items_raw)
    audit("update", "purchase-orders", "PurchaseOrder", po.id, new_values={"reference": po.reference})
    db.session.commit()
    return po


def send_purchase_order(po_id):
    po = get_purchase_order(po_id)
    _guard_status(po, {PurchaseOrderStatus.DRAFT}, "ORDER_NOT_SENDABLE")
    po.status = PurchaseOrderStatus.SENT
    po.updated_at = datetime.now(timezone.utc)
    audit("validate", "purchase-orders", "PurchaseOrder", po.id, new_values={"status": po.status.value})
    db.session.commit()
    return po


def cancel_purchase_order(po_id):
    po = get_purchase_order(po_id)
    _guard_status(po, {PurchaseOrderStatus.DRAFT, PurchaseOrderStatus.SENT}, "ORDER_NOT_CANCELLABLE")
    po.status = PurchaseOrderStatus.CANCELLED
    po.updated_at = datetime.now(timezone.utc)
    audit("cancel", "purchase-orders", "PurchaseOrder", po.id, new_values={"status": po.status.value})
    db.session.commit()
    return po


# ---------------------------------------------------------------------------
# Réceptions de marchandises
# ---------------------------------------------------------------------------

def list_goods_receipts(page=1, limit=20, purchase_order_id=None, search=None):
    query = GoodsReceipt.query
    if purchase_order_id is not None:
        query = query.filter(GoodsReceipt.purchase_order_id == purchase_order_id)
    if search:
        query = query.filter(GoodsReceipt.reference.ilike(f"%{search}%"))
    total = query.count()
    items = query.order_by(GoodsReceipt.id.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"items": [r.to_dict() for r in items], "page": page, "limit": limit, "total": total}


def get_goods_receipt(receipt_id):
    receipt = db.session.get(GoodsReceipt, receipt_id)
    if not receipt:
        raise NotFoundError("Réception introuvable.", code="GOODS_RECEIPT_NOT_FOUND")
    return receipt


def create_goods_receipt(data):
    validated = GoodsReceiptCreateSchema().load(data)
    po = get_purchase_order(validated["purchase_order_id"])
    _guard_status(po, {PurchaseOrderStatus.SENT}, "ORDER_NOT_RECEIVABLE")
    items_raw = validated.pop("items")
    receipt = GoodsReceipt(reference=_next_receipt_reference(), **validated)
    receipt.items = []
    for item_data in items_raw:
        po_item = _get_po_item(po, item_data["purchase_order_item_id"])
        _validate_receipt_amount(po_item, item_data["quantity_received"])
        receipt.items.append(GoodsReceiptItem(**item_data))
    db.session.add(receipt)
    _apply_receipt_to_po(po, receipt)
    stock_service.receive_stock_from_receipt_at_create(receipt, po)
    audit("create", "goods-receipts", "GoodsReceipt", receipt.id, new_values={"reference": receipt.reference})
    db.session.commit()
    return receipt


def _apply_receipt_to_po(po, receipt):
    received_total = 0
    for item in receipt.items:
        po_item = db.session.get(PurchaseOrderItem, item.purchase_order_item_id)
        po_item.quantity_received = (po_item.quantity_received or 0) + item.quantity_received
        received_total += item.quantity_received
    po.delivered_qty = (po.delivered_qty or 0) + received_total
    po.updated_at = datetime.now(timezone.utc)
    if _po_fully_received(po):
        po.status = PurchaseOrderStatus.RECEIVED


def _po_fully_received(po):
    for item in po.items:
        if (item.quantity_received or 0) < (item.quantity or 0):
            return False
    return True


def _get_po_item(po, item_id):
    for item in po.items:
        if item.id == item_id:
            return item
    raise ValidationError(
        f"Article {item_id} n'appartient pas à la commande d'achat.",
        code="ITEM_NOT_IN_ORDER",
    )


def _validate_receipt_amount(po_item, qty):
    remaining = (po_item.quantity or 0) - (po_item.quantity_received or 0)
    if remaining <= 0:
        raise ConflictError(
            "Cet article a déjà été reçu en totalité.", code="ITEM_ALREADY_RECEIVED"
        )
    if qty > remaining:
        raise ValidationError(
            f"La quantité reçue dépasse le reste à recevoir ({remaining}).",
            code="RECEIPT_EXCEEDS_ORDER",
        )


def cancel_goods_receipt(receipt_id):
    receipt = get_goods_receipt(receipt_id)
    if receipt.status in (GoodsReceiptStatus.COMPLETE,):
        raise ConflictError(
            "Impossible d'annuler une réception complète.",
            code="RECEIPT_ALREADY_COMPLETE",
        )
    old_status = receipt.status.value
    receipt.status = GoodsReceiptStatus.CANCELLED
    receipt.updated_at = datetime.now(timezone.utc)
    audit("cancel", "goods-receipts", "GoodsReceipt", receipt.id,
          old_values={"status": old_status}, new_values={"status": "cancelled"})
    db.session.commit()
    return receipt


def update_goods_receipt(receipt_id, data):
    receipt = get_goods_receipt(receipt_id)
    if receipt.status in (GoodsReceiptStatus.COMPLETE,):
        raise ConflictError(
            "Impossible de modifier une réception complète.",
            code="RECEIPT_NOT_EDITABLE",
        )
    if "status" in data:
        raise ValidationError(
            "Le statut d'une réception se modifie via ses transitions dédiées.",
            code="STATUS_NOT_DIRECTLY_SETTABLE",
        )
    for field in ("comment",):
        if field in data:
            setattr(receipt, field, data[field])
    audit("update", "goods-receipts", "GoodsReceipt", receipt.id, new_values=data)
    db.session.commit()
    return receipt


# ---------------------------------------------------------------------------
# Aides internes
# ---------------------------------------------------------------------------

def _validate_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        raise ValidationError(f"Fournisseur introuvable : {supplier_id}", code="UNKNOWN_SUPPLIER")
    if not supplier.is_active:
        raise ValidationError("Fournisseur désactivé.", code="SUPPLIER_DISABLED")


def _attach_items(po, items):
    po.items = _attach_items_prepare(items)


def _replace_items(po, items):
    po.items = _attach_items_prepare(items)


def _attach_items_prepare(items):
    raw_ids = set()
    result = []
    for item_data in items:
        _validate_raw_material(item_data["raw_material_id"])
        if item_data["raw_material_id"] in raw_ids:
            raise ValidationError(
                "Plusieurs lignes pour la même matière première.",
                code="DUPLICATE_ORDER_LINE",
            )
        raw_ids.add(item_data["raw_material_id"])
        result.append(PurchaseOrderItem(**item_data))
    return result


def _validate_raw_material(raw_material_id):
    if not db.session.get(RawMaterial, raw_material_id):
        raise ValidationError(f"Matière première introuvable : {raw_material_id}", code="UNKNOWN_RAW_MATERIAL")


def _guard_status(po, allowed, error_code):
    if po.status not in allowed:
        raise ConflictError("État de commande non autorisé pour cette opération.", code=error_code)


_PURCHASING_REFERENCE_LOCKS = {"ACH": 56, "REC": 57}


def _next_po_reference():
    return _next_reference("purchase_orders", "ACH")


def _next_receipt_reference():
    return _next_reference("goods_receipts", "REC")


def _next_reference(table, prefix):
    lock_key = _PURCHASING_REFERENCE_LOCKS.get(prefix)
    if lock_key:
        db.session.execute(db.text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_key})
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    existing = PurchasesQuery.last(table, prefix, today)
    if existing is None:
        return f"{prefix}-{today}-0001"
    seq = int(existing.rsplit("-", 1)[1]) + 1
    return f"{prefix}-{today}-{seq:04d}"


class PurchasesQuery:
    @staticmethod
    def last(table, prefix, today):
        return db.session.execute(
            db.text(
                f"SELECT reference FROM {table} "
                f"WHERE reference LIKE :like ORDER BY reference DESC LIMIT 1"
            ),
            {"like": f"{prefix}-{today}-%"},
        ).scalar()