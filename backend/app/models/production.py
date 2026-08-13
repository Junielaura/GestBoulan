from datetime import datetime, timezone
from enum import Enum as PyEnum

from app.extensions import db


class ProductionOrderStatus(PyEnum):
    BROUILLON = "brouillon"
    PLANIFIE = "planifie"
    VALIDE = "valide"
    PREPARATION = "preparation"
    EN_PRODUCTION = "en_production"
    CONTROLE_QUALITE = "controle_qualite"
    TERMINE = "termine"
    LIBERE = "libere"
    ANNULE = "annule"


class WorkCenterStatus(PyEnum):
    ACTIF = "actif"
    INACTIF = "inactif"
    MAINTENANCE = "maintenance"


class ProductionScheduleStatus(PyEnum):
    PLANIFIE = "planifie"
    EN_COURS = "en_cours"
    TERMINEE = "terminee"
    REPORTEE = "reportee"


_ORDER_TRANSITIONS = {
    ProductionOrderStatus.BROUILLON: {ProductionOrderStatus.PLANIFIE, ProductionOrderStatus.ANNULE},
    ProductionOrderStatus.PLANIFIE: {ProductionOrderStatus.VALIDE, ProductionOrderStatus.ANNULE},
    ProductionOrderStatus.VALIDE: {ProductionOrderStatus.PREPARATION, ProductionOrderStatus.ANNULE},
    ProductionOrderStatus.PREPARATION: {ProductionOrderStatus.EN_PRODUCTION},
    ProductionOrderStatus.EN_PRODUCTION: {ProductionOrderStatus.CONTROLE_QUALITE},
    ProductionOrderStatus.CONTROLE_QUALITE: {ProductionOrderStatus.TERMINE},
    ProductionOrderStatus.TERMINE: {ProductionOrderStatus.LIBERE},
    ProductionOrderStatus.LIBERE: set(),
    ProductionOrderStatus.ANNULE: set(),
}


def order_can_transition(frm, to):
    return to in _ORDER_TRANSITIONS.get(frm, set())


class WorkCenter(db.Model):
    __tablename__ = "work_centers"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    label = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)
    capacity_hours_per_day = db.Column(db.Numeric(6, 2), nullable=False, default=8)
    status = db.Column(db.Enum(WorkCenterStatus), nullable=False, default=WorkCenterStatus.ACTIF)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def soft_delete(self):
        self.is_active = False
        self.deactivated_at = datetime.now(timezone.utc)

    def to_dict(self):
        return {
            "id": self.id, "code": self.code, "label": self.label,
            "description": self.description,
            "capacity_hours_per_day": float(self.capacity_hours_per_day) if self.capacity_hours_per_day is not None else None,
            "status": self.status.value if isinstance(self.status, WorkCenterStatus) else self.status,
            "is_active": self.is_active,
        }


class ProductionOrder(db.Model):
    __tablename__ = "production_orders"
    __table_args__ = (
        db.CheckConstraint("qty_prevue > 0", name="ck_po_qty_prevue_positive"),
        db.CheckConstraint("qty_produite >= 0", name="ck_po_qty_produite_nonneg"),
        db.CheckConstraint("qty_rejetee >= 0", name="ck_po_qty_rejetee_nonneg"),
        db.CheckConstraint("pertes_qty >= 0", name="ck_po_pertes_nonneg"),
        db.CheckConstraint("temps_prevu_min >= 0", name="ck_po_temps_prevu_nonneg"),
        db.CheckConstraint("temps_reel_min >= 0", name="ck_po_temps_reel_nonneg"),
        db.CheckConstraint("operateurs >= 0", name="ck_po_operateurs_nonneg"),
        db.CheckConstraint("rendement IS NULL OR rendement > 0", name="ck_po_rendement_positive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    recipe_version_id = db.Column(db.Integer, db.ForeignKey("recipe_versions.id"), nullable=False, index=True)
    work_center_id = db.Column(db.Integer, db.ForeignKey("work_centers.id"), nullable=True, index=True)
    qty_prevue = db.Column(db.Numeric(14, 3), nullable=False)
    qty_produite = db.Column(db.Numeric(14, 3), nullable=False, default=0)
    qty_rejetee = db.Column(db.Numeric(14, 3), nullable=False, default=0)
    pertes_qty = db.Column(db.Numeric(14, 3), nullable=False, default=0)
    rendement = db.Column(db.Numeric(8, 2), nullable=True)
    temps_prevu_min = db.Column(db.Numeric(10, 2), nullable=True)
    temps_reel_min = db.Column(db.Numeric(10, 2), nullable=True)
    operateurs = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.Enum(ProductionOrderStatus), nullable=False, default=ProductionOrderStatus.BROUILLON)
    priority = db.Column(db.Integer, nullable=False, default=5)
    is_urgent = db.Column(db.Boolean, nullable=False, default=False)
    date_planifiee = db.Column(db.Date, nullable=True)
    started_at = db.Column(db.DateTime(timezone=True), nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    released_at = db.Column(db.DateTime(timezone=True), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    product = db.relationship("Product", lazy="selectin")
    recipe_version = db.relationship("RecipeVersion", lazy="selectin")
    work_center = db.relationship("WorkCenter", lazy="selectin")
    consumptions = db.relationship("ProductionConsumption", backref="order", lazy="selectin", cascade="all, delete-orphan")
    outputs = db.relationship("ProductionOutput", backref="order", lazy="selectin", cascade="all, delete-orphan")
    losses = db.relationship("ProductionLoss", backref="order", lazy="selectin", cascade="all, delete-orphan")
    schedules = db.relationship("ProductionSchedule", backref="order", lazy="selectin", cascade="all, delete-orphan")

    def soft_delete(self):
        self.is_active = False
        self.deactivated_at = datetime.now(timezone.utc)

    def to_dict(self, include_details=True):
        data = {
            "id": self.id, "reference": self.reference,
            "product_id": self.product_id, "recipe_version_id": self.recipe_version_id,
            "work_center_id": self.work_center_id,
            "qty_prevue": float(self.qty_prevue) if self.qty_prevue is not None else None,
            "qty_produite": float(self.qty_produite) if self.qty_produite is not None else None,
            "qty_rejetee": float(self.qty_rejetee) if self.qty_rejetee is not None else None,
            "pertes_qty": float(self.pertes_qty) if self.pertes_qty is not None else None,
            "rendement": float(self.rendement) if self.rendement is not None else None,
            "temps_prevu_min": float(self.temps_prevu_min) if self.temps_prevu_min is not None else None,
            "temps_reel_min": float(self.temps_reel_min) if self.temps_reel_min is not None else None,
            "operateurs": self.operateurs,
            "status": self.status.value if isinstance(self.status, ProductionOrderStatus) else self.status,
            "priority": self.priority, "is_urgent": self.is_urgent,
            "date_planifiee": self.date_planifiee.isoformat() if self.date_planifiee else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "released_at": self.released_at.isoformat() if self.released_at else None,
            "notes": self.notes, "is_active": self.is_active,
        }
        if include_details:
            data["product"] = self.product.to_dict() if self.product else None
            data["recipe_version"] = self.recipe_version.to_dict(include_ingredients=True) if self.recipe_version else None
            data["work_center"] = self.work_center.to_dict() if self.work_center else None
            data["consumptions"] = [c.to_dict() for c in self.consumptions]
            data["outputs"] = [o.to_dict() for o in self.outputs]
            data["losses"] = [l.to_dict() for l in self.losses]
            data["schedules"] = [s.to_dict() for s in self.schedules]
        return data


class ProductionOrderItem(db.Model):
    __tablename__ = "production_order_items"

    id = db.Column(db.Integer, primary_key=True)
    production_order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    qty_prevue = db.Column(db.Numeric(14, 3), nullable=False)
    qty_produite = db.Column(db.Numeric(14, 3), nullable=False, default=0)
    qty_rejetee = db.Column(db.Numeric(14, 3), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id, "production_order_id": self.production_order_id,
            "product_id": self.product_id,
            "qty_prevue": float(self.qty_prevue) if self.qty_prevue is not None else None,
            "qty_produite": float(self.qty_produite) if self.qty_produite is not None else None,
            "qty_rejetee": float(self.qty_rejetee) if self.qty_rejetee is not None else None,
        }


class ProductionConsumption(db.Model):
    __tablename__ = "production_consumptions"
    __table_args__ = (
        db.CheckConstraint("qty > 0", name="ck_cons_qty_positive"),
        db.CheckConstraint("pertes_qty >= 0", name="ck_cons_pertes_nonneg"),
    )

    id = db.Column(db.Integer, primary_key=True)
    production_order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    raw_material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=False, index=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=True, index=True)
    qty = db.Column(db.Numeric(14, 3), nullable=False)
    pertes_qty = db.Column(db.Numeric(14, 3), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    raw_material = db.relationship("RawMaterial", lazy="selectin")
    batch = db.relationship("StockBatch", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id, "production_order_id": self.production_order_id,
            "raw_material_id": self.raw_material_id, "batch_id": self.batch_id,
            "qty": float(self.qty) if self.qty is not None else None,
            "pertes_qty": float(self.pertes_qty) if self.pertes_qty is not None else None,
            "raw_material": self.raw_material.to_dict() if self.raw_material else None,
            "batch": self.batch.to_dict() if self.batch else None,
        }


class ProductionOutput(db.Model):
    __tablename__ = "production_outputs"
    __table_args__ = (
        db.CheckConstraint("qty > 0", name="ck_out_qty_positive"),
        db.CheckConstraint("qty_rejetee >= 0", name="ck_out_qty_rejetee_nonneg"),
    )

    id = db.Column(db.Integer, primary_key=True)
    production_order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=True, index=True)
    qty = db.Column(db.Numeric(14, 3), nullable=False)
    qty_rejetee = db.Column(db.Numeric(14, 3), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    product = db.relationship("Product", lazy="selectin")
    batch = db.relationship("StockBatch", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id, "production_order_id": self.production_order_id,
            "product_id": self.product_id, "batch_id": self.batch_id,
            "qty": float(self.qty) if self.qty is not None else None,
            "qty_rejetee": float(self.qty_rejetee) if self.qty_rejetee is not None else None,
            "product": self.product.to_dict() if self.product else None,
            "batch": self.batch.to_dict() if self.batch else None,
        }


class ProductionLoss(db.Model):
    __tablename__ = "production_losses"
    __table_args__ = (
        db.CheckConstraint("qty > 0", name="ck_loss_qty_positive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    production_order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    raw_material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=True, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True, index=True)
    type_perte = db.Column(db.String(40), nullable=False, default="autre")
    qty = db.Column(db.Numeric(14, 3), nullable=False)
    motif = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id, "production_order_id": self.production_order_id,
            "raw_material_id": self.raw_material_id, "product_id": self.product_id,
            "type_perte": self.type_perte,
            "qty": float(self.qty) if self.qty is not None else None,
            "motif": self.motif,
        }


class ProductionSchedule(db.Model):
    __tablename__ = "production_schedules"

    id = db.Column(db.Integer, primary_key=True)
    production_order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    work_center_id = db.Column(db.Integer, db.ForeignKey("work_centers.id"), nullable=False, index=True)
    date_planifiee = db.Column(db.Date, nullable=False)
    priority = db.Column(db.Integer, nullable=False, default=5)
    status = db.Column(db.Enum(ProductionScheduleStatus), nullable=False, default=ProductionScheduleStatus.PLANIFIE)
    duree_prevue_min = db.Column(db.Numeric(10, 2), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    work_center = db.relationship("WorkCenter", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id, "production_order_id": self.production_order_id,
            "work_center_id": self.work_center_id,
            "date_planifiee": self.date_planifiee.isoformat() if self.date_planifiee else None,
            "priority": self.priority,
            "status": self.status.value if isinstance(self.status, ProductionScheduleStatus) else self.status,
            "duree_prevue_min": float(self.duree_prevue_min) if self.duree_prevue_min is not None else None,
            "work_center": self.work_center.to_dict() if self.work_center else None,
        }
