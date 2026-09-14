from datetime import datetime, timezone

from enum import Enum as PyEnum

from app.extensions import db
from app.models.base import SoftDeleteMixin, TimestampMixin, VersionMixin
from app.models.reference import Unit


ENUM_VALUES = lambda cls: [m.value for m in cls]


class PurchaseOrderStatus(PyEnum):
    DRAFT = "draft"
    SENT = "sent"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class GoodsReceiptStatus(PyEnum):
    PENDING = "pending"
    PARTIAL = "partial"
    COMPLETE = "complete"


class Supplier(SoftDeleteMixin, VersionMixin, TimestampMixin, db.Model):
    __tablename__ = "suppliers"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    address = db.Column(db.Text, nullable=True)

    contacts = db.relationship("SupplierContact", backref="supplier", lazy="selectin", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
            "version": self.version,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class SupplierContact(db.Model):
    __tablename__ = "supplier_contacts"


    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(50), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "supplier_id": self.supplier_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
        }


class PurchaseOrder(db.Model):
    __tablename__ = "purchase_orders"


    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"), nullable=False, index=True)
    status = db.Column(
        db.Enum(PurchaseOrderStatus, values_callable=ENUM_VALUES),
        nullable=False, default=PurchaseOrderStatus.DRAFT,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    delivered_qty = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    comment = db.Column(db.Text, nullable=True)

    supplier = db.relationship("Supplier", lazy="selectin")
    items = db.relationship("PurchaseOrderItem", backref="purchase_order", lazy="selectin", cascade="all, delete-orphan")
    receipts = db.relationship("GoodsReceipt", backref="purchase_order", lazy="selectin", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "supplier_id": self.supplier_id,
            "status": self.status.value if isinstance(self.status, PurchaseOrderStatus) else self.status,
            "delivered_qty": float(self.delivered_qty or 0),
            "comment": self.comment,
        }


class PurchaseOrderItem(db.Model):
    __tablename__ = "purchase_order_items"


    id = db.Column(db.Integer, primary_key=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False, index=True)
    raw_material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=False)
    quantity = db.Column(db.Numeric(14, 2), nullable=False)
    unit_price = db.Column(db.Numeric(14, 2), nullable=False)
    quantity_received = db.Column(db.Numeric(14, 2), nullable=False, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "purchase_order_id": self.purchase_order_id,
            "raw_material_id": self.raw_material_id,
            "quantity": float(self.quantity or 0),
            "unit_price": float(self.unit_price or 0),
            "quantity_received": float(self.quantity_received or 0),
        }


class GoodsReceipt(db.Model):
    __tablename__ = "goods_receipts"


    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.id"), nullable=False, index=True)
    delivered_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    status = db.Column(
        db.Enum(GoodsReceiptStatus, values_callable=ENUM_VALUES),
        nullable=False, default=GoodsReceiptStatus.PENDING,
    )
    comment = db.Column(db.Text, nullable=True)

    items = db.relationship("GoodsReceiptItem", backref="goods_receipt", lazy="selectin", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "purchase_order_id": self.purchase_order_id,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
            "status": self.status.value if isinstance(self.status, GoodsReceiptStatus) else self.status,
            "comment": self.comment,
        }


class GoodsReceiptItem(db.Model):
    __tablename__ = "goods_receipt_items"


    id = db.Column(db.Integer, primary_key=True)
    goods_receipt_id = db.Column(db.Integer, db.ForeignKey("goods_receipts.id"), nullable=False, index=True)
    purchase_order_item_id = db.Column(db.Integer, db.ForeignKey("purchase_order_items.id"), nullable=False, index=True)
    quantity_received = db.Column(db.Numeric(14, 2), nullable=False)
    condition = db.Column(db.String(50), nullable=False, default="ok")

    purchase_order_item = db.relationship("PurchaseOrderItem", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "goods_receipt_id": self.goods_receipt_id,
            "purchase_order_item_id": self.purchase_order_item_id,
            "quantity_received": float(self.quantity_received or 0),
            "condition": self.condition,
        }