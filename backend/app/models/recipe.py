from enum import Enum as PyEnum

from datetime import datetime, timezone

from app.extensions import db


class RecipeVersionStatus(PyEnum):
    DRAFT = "draft"
    CURRENT = "current"
    ARCHIVED = "archived"


class Recipe(db.Model):
    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id"), nullable=False, index=True
    )
    label = db.Column(db.String(160), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default="true")
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), server_default=db.func.now()
    )
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), server_default=db.func.now()
    )

    versions = db.relationship(
        "RecipeVersion", cascade="all, delete-orphan", lazy="select", backref="recipe"
    )
    product = db.relationship("Product", lazy="selectin")

    __table_args__ = (
        db.UniqueConstraint("product_id", "code", name="uq_recipe_product_code"),
    )

    def current_version(self):
        for v in self.versions:
            if v.status == RecipeVersionStatus.CURRENT.value:
                return v
        return None

    def draft_version(self):
        for v in self.versions:
            if v.status == RecipeVersionStatus.DRAFT.value:
                return v
        return None

    def to_dict(self, include_current=False):
        data = {
            "id": self.id,
            "code": self.code,
            "product_id": self.product_id,
            "label": self.label,
            "is_active": self.is_active,
            "product": self.product.to_dict() if self.product else None,
        }
        if include_current:
            v = self.current_version()
            data["current_version"] = v.to_dict(include_ingredients=True) if v else None
        return data


class RecipeVersion(db.Model):
    __tablename__ = "recipe_versions"

    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(
        db.Integer, db.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version = db.Column(db.String(20), nullable=False)
    status = db.Column(
        db.String(20), nullable=False, default=RecipeVersionStatus.DRAFT.value, server_default=RecipeVersionStatus.DRAFT.value
    )
    yield_qty = db.Column(db.Numeric(14, 2), nullable=False)
    prep_minutes = db.Column(db.Integer, nullable=True)
    cook_minutes = db.Column(db.Integer, nullable=True)
    temperature_c = db.Column(db.Numeric(6, 2), nullable=True)
    instructions = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), server_default=db.func.now()
    )
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), server_default=db.func.now()
    )

    ingredients = db.relationship(
        "RecipeIngredient", cascade="all, delete-orphan", lazy="selectin", backref="version"
    )

    __table_args__ = (
        db.UniqueConstraint("recipe_id", "version", name="uq_recipe_version"),
        db.CheckConstraint("yield_qty > 0", name="ck_recipe_version_yield_positive"),
    )

    def is_editable(self):
        return self.status == RecipeVersionStatus.DRAFT.value

    def to_dict(self, include_ingredients=False):
        data = {
            "id": self.id,
            "recipe_id": self.recipe_id,
            "version": self.version,
            "status": self.status,
            "yield_qty": float(self.yield_qty),
            "prep_minutes": self.prep_minutes,
            "cook_minutes": self.cook_minutes,
            "temperature_c": float(self.temperature_c) if self.temperature_c is not None else None,
            "instructions": self.instructions,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_ingredients:
            data["ingredients"] = [i.to_dict(include_material=True) for i in self.ingredients]
        return data


class RecipeIngredient(db.Model):
    __tablename__ = "recipe_ingredients"

    id = db.Column(db.Integer, primary_key=True)
    version_id = db.Column(
        db.Integer, db.ForeignKey("recipe_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    raw_material_id = db.Column(
        db.Integer, db.ForeignKey("raw_materials.id"), nullable=False, index=True
    )
    quantity = db.Column(db.Numeric(14, 3), nullable=False)
    loss_pct = db.Column(db.Numeric(6, 2), nullable=False, default=0, server_default="0")

    raw_material = db.relationship("RawMaterial", lazy="selectin")

    __table_args__ = (
        db.UniqueConstraint("version_id", "raw_material_id", name="uq_recipe_version_ingredient"),
        db.CheckConstraint("quantity > 0", name="ck_recipe_ingredient_qty_positive"),
        db.CheckConstraint("loss_pct >= 0", name="ck_recipe_ingredient_loss_nonneg"),
    )

    def to_dict(self, include_material=False):
        data = {
            "id": self.id,
            "version_id": self.version_id,
            "raw_material_id": self.raw_material_id,
            "quantity": float(self.quantity),
            "loss_pct": float(self.loss_pct or 0),
        }
        if include_material and self.raw_material:
            data["raw_material"] = {
                "id": self.raw_material.id,
                "reference": self.raw_material.reference,
                "label": self.raw_material.label,
                "unit_code": self.raw_material.unit.code if self.raw_material.unit else None,
            }
        return data
