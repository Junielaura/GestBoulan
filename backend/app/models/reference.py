from datetime import datetime, timezone

from app.extensions import db
from app.models.base import TimestampMixin, VersionMixin


class SoftDeleteMixin:
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def soft_delete(self):
        self.is_active = False
        self.deactivated_at = datetime.now(timezone.utc)

    def reactivate(self):
        self.is_active = True
        self.deactivated_at = None


class Unit(SoftDeleteMixin, VersionMixin, TimestampMixin, db.Model):
    __tablename__ = "units"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    label = db.Column(db.String(80), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "version": self.version,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class ProductCategory(SoftDeleteMixin, VersionMixin, TimestampMixin, db.Model):
    __tablename__ = "product_categories"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "description": self.description,
            "version": self.version,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class RawMaterialCategory(SoftDeleteMixin, VersionMixin, TimestampMixin, db.Model):
    __tablename__ = "raw_material_categories"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "description": self.description,
            "version": self.version,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class Product(SoftDeleteMixin, VersionMixin, TimestampMixin, db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    label = db.Column(db.String(160), nullable=False)
    category_id = db.Column(
        db.Integer, db.ForeignKey("product_categories.id"), nullable=True, index=True
    )
    unit_id = db.Column(db.Integer, db.ForeignKey("units.id"), nullable=False, index=True)
    sale_price = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    packaging = db.Column(db.String(80), nullable=True)
    stock_min = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    stock_alert = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    is_finished = db.Column(db.Boolean, nullable=False, default=True)

    category = db.relationship("ProductCategory", lazy="selectin")
    unit = db.relationship("Unit", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "label": self.label,
            "category_id": self.category_id,
            "category_label": self.category.label if self.category else None,
            "unit_id": self.unit_id,
            "unit_label": self.unit.label if self.unit else None,
            "sale_price": float(self.sale_price or 0),
            "packaging": self.packaging,
            "stock_min": float(self.stock_min or 0),
            "stock_alert": float(self.stock_alert or 0),
            "is_finished": self.is_finished,
            "version": self.version,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class RawMaterial(SoftDeleteMixin, VersionMixin, TimestampMixin, db.Model):
    __tablename__ = "raw_materials"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    label = db.Column(db.String(160), nullable=False)
    category_id = db.Column(
        db.Integer, db.ForeignKey("raw_material_categories.id"), nullable=True, index=True
    )
    unit_id = db.Column(db.Integer, db.ForeignKey("units.id"), nullable=False, index=True)
    purchase_price = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    packaging = db.Column(db.String(80), nullable=True)
    stock_min = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    stock_alert = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    is_finished = db.Column(db.Boolean, nullable=False, default=False)

    category = db.relationship("RawMaterialCategory", lazy="selectin")
    unit = db.relationship("Unit", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "label": self.label,
            "category_id": self.category_id,
            "category_label": self.category.label if self.category else None,
            "unit_id": self.unit_id,
            "unit_label": self.unit.label if self.unit else None,
            "purchase_price": float(self.purchase_price or 0),
            "packaging": self.packaging,
            "stock_min": float(self.stock_min or 0),
            "stock_alert": float(self.stock_alert or 0),
            "is_finished": self.is_finished,
            "version": self.version,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }
