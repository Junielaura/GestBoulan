from datetime import datetime, timezone
from enum import Enum as PyEnum

from app.extensions import db


ENUM_VALUES = lambda cls: [m.value for m in cls]


class StockMovementDirection(PyEnum):
    IN = "in"
    OUT = "out"


class StockMovementType(PyEnum):
    RECEIPT = "receipt"
    ADJUSTMENT = "adjustment"
    INVENTORY = "inventory"
    PRODUCTION_CONSUME = "production_consume"
    PRODUCTION_OUTPUT = "production_output"
    SALE = "sale"
    RESERVATION = "reservation"


class AdjustmentStatus(PyEnum):
    DRAFT = "draft"
    VALIDATED = "validated"
    CANCELLED = "cancelled"


class InventoryStatus(PyEnum):
    DRAFT = "draft"
    COMPLETE = "complete"
    VALIDATED = "validated"


class ActiveMixin:
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def soft_delete(self):
        self.is_active = False
        self.deactivated_at = datetime.now(timezone.utc)


class StockLocation(ActiveMixin, db.Model):
    __tablename__ = "stock_locations"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False)
    site = db.Column(db.String(120), nullable=False, default="Usine principale")
    warehouse = db.Column(db.String(120), nullable=True)
    zone = db.Column(db.String(80), nullable=True)
    is_default = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "site": self.site,
            "warehouse": self.warehouse,
            "zone": self.zone,
            "is_default": self.is_default,
            "is_active": self.is_active,
        }


class StockBatch(db.Model):
    __tablename__ = "stock_batches"
    __table_args__ = (
        db.UniqueConstraint("material_id", "external_reference", name="uq_batch_material_external"),
        db.UniqueConstraint("product_id", "external_reference", name="uq_batch_product_external"),
        db.CheckConstraint(
            "(material_id IS NOT NULL)::int + (product_id IS NOT NULL)::int = 1",
            name="ck_batch_material_xor_product",
        ),
        db.Index("ix_stock_batches_blocked", "blocked"),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=True, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True, index=True)
    production_order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id"), nullable=True, index=True)
    parent_batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=True, index=True)
    location_id = db.Column(db.Integer, db.ForeignKey("stock_locations.id"), nullable=False, index=True)
    received_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    expiry_date = db.Column(db.DateTime(timezone=True), nullable=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"), nullable=True)
    external_reference = db.Column(db.String(80), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    blocked = db.Column(db.Boolean, nullable=True, default=False)

    material = db.relationship("RawMaterial", lazy="selectin")
    product = db.relationship("Product", lazy="selectin")
    location = db.relationship("StockLocation", lazy="selectin")
    production_order = db.relationship("ProductionOrder", lazy="selectin")
    supplier = db.relationship("Supplier", lazy="selectin")
    parent_batch = db.relationship(
        "StockBatch", remote_side="StockBatch.id",
        backref="child_batches", foreign_keys="StockBatch.parent_batch_id",
    )
    movements = db.relationship("StockMovement", backref="batch", lazy="selectin", cascade="all, delete-orphan")

    @property
    def is_finished(self):
        return self.product_id is not None

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "material_id": self.material_id,
            "product_id": self.product_id,
            "production_order_id": self.production_order_id,
            "parent_batch_id": self.parent_batch_id,
            "location_id": self.location_id,
            "received_at": self.received_at.isoformat() if self.received_at else None,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "supplier_id": self.supplier_id,
            "external_reference": self.external_reference,
            "is_active": self.is_active,
            "blocked": self.blocked,
            "is_finished": self.is_finished,
        }


class StockMovement(db.Model):
    __tablename__ = "stock_movements"
    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_movement_quantity_positive"),
        db.CheckConstraint("unit_cost IS NULL OR unit_cost >= 0", name="ck_movement_unit_cost"),
    )

    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=False, index=True)
    direction = db.Column(
        db.Enum(StockMovementDirection, values_callable=ENUM_VALUES), nullable=False
    )
    movement_type = db.Column(
        db.Enum(StockMovementType, values_callable=ENUM_VALUES), nullable=False
    )
    quantity = db.Column(db.Numeric(14, 2), nullable=False)
    unit_cost = db.Column(db.Numeric(14, 2), nullable=True)
    reference = db.Column(db.String(80), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    notes = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "batch_id": self.batch_id,
            "direction": self.direction.value if isinstance(self.direction, StockMovementDirection) else self.direction,
            "movement_type": self.movement_type.value if isinstance(self.movement_type, StockMovementType) else self.movement_type,
            "quantity": float(self.quantity or 0),
            "unit_cost": float(self.unit_cost) if self.unit_cost is not None else None,
            "reference": self.reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "user_id": self.user_id,
            "notes": self.notes,
        }


class StockAdjustment(db.Model):
    __tablename__ = "stock_adjustments"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    reason = db.Column(db.String(255), nullable=False)
    status = db.Column(
        db.Enum(AdjustmentStatus, values_callable=ENUM_VALUES),
        nullable=False, default=AdjustmentStatus.DRAFT,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    validated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_by = db.Column(db.Integer, nullable=True)
    validated_by = db.Column(db.Integer, nullable=True)

    lines = db.relationship("StockAdjustmentLine", backref="adjustment", lazy="selectin", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "reason": self.reason,
            "status": self.status.value if isinstance(self.status, AdjustmentStatus) else self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "validated_at": self.validated_at.isoformat() if self.validated_at else None,
        }


class StockAdjustmentLine(db.Model):
    __tablename__ = "stock_adjustment_lines"

    id = db.Column(db.Integer, primary_key=True)
    adjustment_id = db.Column(db.Integer, db.ForeignKey("stock_adjustments.id"), nullable=False, index=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=False, index=True)
    direction = db.Column(
        db.Enum(StockMovementDirection, values_callable=ENUM_VALUES), nullable=False
    )
    quantity = db.Column(db.Numeric(14, 2), nullable=False)
    unit_cost = db.Column(db.Numeric(14, 2), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "adjustment_id": self.adjustment_id,
            "batch_id": self.batch_id,
            "direction": self.direction.value if isinstance(self.direction, StockMovementDirection) else self.direction,
            "quantity": float(self.quantity or 0),
            "unit_cost": float(self.unit_cost) if self.unit_cost is not None else None,
        }


class StockInventory(db.Model):
    __tablename__ = "stock_inventories"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    location_id = db.Column(db.Integer, db.ForeignKey("stock_locations.id"), nullable=False, index=True)
    status = db.Column(
        db.Enum(InventoryStatus, values_callable=ENUM_VALUES),
        nullable=False, default=InventoryStatus.DRAFT,
    )
    counted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    created_by = db.Column(db.Integer, nullable=True)
    validated_by = db.Column(db.Integer, nullable=True)

    location = db.relationship("StockLocation", lazy="selectin")
    lines = db.relationship("StockInventoryLine", backref="inventory", lazy="selectin", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "location_id": self.location_id,
            "status": self.status.value if isinstance(self.status, InventoryStatus) else self.status,
            "counted_at": self.counted_at.isoformat() if self.counted_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class StockInventoryLine(db.Model):
    __tablename__ = "stock_inventory_lines"

    id = db.Column(db.Integer, primary_key=True)
    inventory_id = db.Column(db.Integer, db.ForeignKey("stock_inventories.id"), nullable=False, index=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=False, index=True)
    book_quantity = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    counted_quantity = db.Column(db.Numeric(14, 2), nullable=True)

    batch = db.relationship("StockBatch", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "inventory_id": self.inventory_id,
            "batch_id": self.batch_id,
            "book_quantity": float(self.book_quantity or 0),
            "counted_quantity": float(self.counted_quantity) if self.counted_quantity is not None else None,
        }