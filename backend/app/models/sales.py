import enum

from datetime import datetime, timezone

from app.extensions import db
from app.models.base import SoftDeleteMixin, TimestampMixin, VersionMixin


class CustomerType(str, enum.Enum):
    PARTICULIER = "particulier"
    GROSSISTE = "grossiste"
    RESTAURANT = "restaurant"
    SUPERMARCHE = "supermarche"
    HOTEL = "hotel"
    BOUTIQUE = "boutique"
    DISTRIBUTEUR = "distributeur"
    ENTREPRISE = "entreprise"


class CustomerStatus(str, enum.Enum):
    ACTIF = "actif"
    INACTIF = "inactif"
    SUSPENDU = "suspendu"


class SalesOrderStatus(str, enum.Enum):
    DRAFT = "draft"
    VALIDATED = "validated"
    RESERVED = "reserved"
    PREPARING = "preparing"
    READY = "ready"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class DeliveryStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class DeliveryItemCondition(str, enum.Enum):
    OK = "ok"
    ABIME = "abime"
    RETOURNE = "retourne"


class Customer(SoftDeleteMixin, VersionMixin, TimestampMixin, db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    customer_type = db.Column(
        db.Enum(CustomerType), nullable=False,
        default=CustomerType.PARTICULIER,
    )
    phone = db.Column(db.String(50), nullable=True)
    email = db.Column(db.String(255), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    payment_terms = db.Column(db.String(50), nullable=True, default="30 jours")
    credit_limit = db.Column(db.Numeric(14, 2), nullable=True, default=0, server_default="0")
    status = db.Column(
        db.Enum(CustomerStatus), nullable=False, default=CustomerStatus.ACTIF,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "customer_type": self.customer_type.value if isinstance(self.customer_type, CustomerType) else self.customer_type,
            "phone": self.phone,
            "email": self.email,
            "address": self.address,
            "city": self.city,
            "payment_terms": self.payment_terms,
            "credit_limit": float(self.credit_limit or 0),
            "status": self.status.value if isinstance(self.status, CustomerStatus) else self.status,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
            "version": self.version,
        }


class SalesOrderItem(db.Model):
    __tablename__ = "sales_order_items"

    id = db.Column(db.Integer, primary_key=True)
    sales_order_id = db.Column(
        db.Integer, db.ForeignKey("sales_orders.id"), nullable=False, index=True
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id"), nullable=False, index=True
    )
    quantity = db.Column(db.Numeric(14, 2), nullable=False)
    unit_price = db.Column(db.Numeric(14, 2), nullable=False)
    discount_percent = db.Column(db.Numeric(5, 2), nullable=True, default=0)
    quantity_delivered = db.Column(
        db.Numeric(14, 2), nullable=False, default=0
    )

    product = db.relationship("Product", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "sales_order_id": self.sales_order_id,
            "product_id": self.product_id,
            "product_label": self.product.label if self.product else None,
            "quantity": float(self.quantity or 0),
            "unit_price": float(self.unit_price or 0),
            "discount_percent": float(self.discount_percent or 0),
            "quantity_delivered": float(self.quantity_delivered or 0),
        }


class SalesOrder(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "sales_orders"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customers.id"), nullable=False, index=True
    )
    status = db.Column(
        db.Enum(SalesOrderStatus), nullable=False, default=SalesOrderStatus.DRAFT
    )
    notes = db.Column(db.Text, nullable=True)
    total_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    discount_amount = db.Column(db.Numeric(14, 2), nullable=True, default=0)
    delivered_qty = db.Column(db.Numeric(14, 2), nullable=False, default=0)

    customer = db.relationship("Customer", lazy="selectin")
    items = db.relationship(
        "SalesOrderItem", backref="sales_order", lazy="selectin", cascade="all, delete-orphan"
    )

    def to_dict(self):
        items_data = [item.to_dict() for item in self.items]
        return {
            "id": self.id,
            "reference": self.reference,
            "customer_id": self.customer_id,
            "customer_name": self.customer.name if self.customer else None,
            "status": self.status.value if isinstance(self.status, SalesOrderStatus) else self.status,
            "notes": self.notes,
            "total_amount": float(self.total_amount or 0),
            "discount_amount": float(self.discount_amount or 0),
            "delivered_qty": float(self.delivered_qty or 0),
            "items": items_data,
        }


class DeliveryItem(db.Model):
    __tablename__ = "delivery_items"

    id = db.Column(db.Integer, primary_key=True)
    delivery_id = db.Column(
        db.Integer, db.ForeignKey("deliveries.id"), nullable=False, index=True
    )
    sales_order_item_id = db.Column(
        db.Integer, db.ForeignKey("sales_order_items.id"), nullable=False, index=True
    )
    quantity = db.Column(db.Numeric(14, 2), nullable=False)
    quantity_delivered = db.Column(
        db.Numeric(14, 2), nullable=False, default=0
    )
    lot_reference = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=True)
    condition = db.Column(
        db.Enum(DeliveryItemCondition), nullable=False, default=DeliveryItemCondition.OK
    )

    sales_order_item = db.relationship("SalesOrderItem", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "delivery_id": self.delivery_id,
            "sales_order_item_id": self.sales_order_item_id,
            "quantity": float(self.quantity or 0),
            "quantity_delivered": float(self.quantity_delivered or 0),
            "lot_reference": self.lot_reference,
            "condition": self.condition.value,
        }


class Delivery(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "deliveries"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customers.id"), nullable=False, index=True
    )
    sales_order_id = db.Column(
        db.Integer, db.ForeignKey("sales_orders.id"), nullable=True, index=True
    )
    status = db.Column(
        db.Enum(DeliveryStatus), nullable=False, default=DeliveryStatus.SCHEDULED
    )
    driver_name = db.Column(db.String(100), nullable=True)
    vehicle_id = db.Column(db.String(50), nullable=True)
    delivery_date = db.Column(db.DateTime(timezone=True), nullable=True)
    address = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    customer = db.relationship("Customer", lazy="selectin")
    sales_order = db.relationship("SalesOrder", lazy="selectin")
    items = db.relationship(
        "DeliveryItem", backref="delivery", lazy="selectin", cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "customer_id": self.customer_id,
            "customer_name": self.customer.name if self.customer else None,
            "sales_order_id": self.sales_order_id,
            "status": self.status.value if isinstance(self.status, DeliveryStatus) else self.status,
            "driver_name": self.driver_name,
            "vehicle_id": self.vehicle_id,
            "delivery_date": (
                self.delivery_date.isoformat() if self.delivery_date else None
            ),
            "address": self.address,
            "notes": self.notes,
            "items": [item.to_dict() for item in self.items],
        }