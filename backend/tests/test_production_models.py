import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.production import (
    ProductionOrder, ProductionOrderStatus, WorkCenter, WorkCenterStatus,
)
from app.models.reference import Product, RawMaterial


def _product_id(app, ref="P-PAIN-001"):
    with app.app_context():
        return db.session.query(Product).filter_by(reference=ref).first().id


def _rm_id(app, ref):
    with app.app_context():
        return db.session.query(RawMaterial).filter_by(reference=ref).first().id


def _wc_id(app, code="WC-CUISSON-01"):
    with app.app_context():
        return db.session.query(WorkCenter).filter_by(code=code).first().id


def test_work_center_unique_code(app):
    with app.app_context():
        db.session.add(WorkCenter(code="WC-DUP-001", label="x"))
        db.session.commit()
        db.session.add(WorkCenter(code="WC-DUP-001", label="y"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_production_order_qty_prevue_must_be_positive(app):
    with app.app_context():
        order = ProductionOrder(
            reference="OF-20260812-9999", product_id=_product_id(app),
            recipe_version_id=1, qty_prevue=-1, status=ProductionOrderStatus.BROUILLON,
        )
        db.session.add(order)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_production_order_reference_format_and_unique(app):
    with app.app_context():
        o1 = ProductionOrder(
            reference="OF-20260812-1001", product_id=_product_id(app),
            recipe_version_id=1, qty_prevue=10, status=ProductionOrderStatus.BROUILLON,
        )
        db.session.add(o1)
        db.session.commit()
        assert o1.reference == "OF-20260812-1001"
        o2 = ProductionOrder(
            reference="OF-20260812-1001", product_id=_product_id(app),
            recipe_version_id=1, qty_prevue=10, status=ProductionOrderStatus.BROUILLON,
        )
        db.session.add(o2)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_order_soft_delete(app):
    with app.app_context():
        o = ProductionOrder(
            reference="OF-20260812-2001", product_id=_product_id(app),
            recipe_version_id=1, qty_prevue=10, status=ProductionOrderStatus.ANNULE,
        )
        db.session.add(o)
        db.session.commit()
        oid = o.id
        o.soft_delete()
        db.session.commit()
        fresh = db.session.get(ProductionOrder, oid)
        assert fresh.is_active is False
        assert fresh.deactivated_at is not None


def test_delete_current_version_blocked_when_order_refers(app):
    """FK RESTRICT : la suppression d'une recette/version référencée par un OF est interdite."""
    with app.app_context():
        from app.models.recipe import Recipe, RecipeVersion
        recipe = db.session.query(Recipe).filter_by(code="R-PAIN-001").first()
        version = recipe.current_version()
        order = ProductionOrder(
            reference="OF-20260812-3001", product_id=recipe.product_id,
            recipe_version_id=version.id, qty_prevue=10,
            status=ProductionOrderStatus.BROUILLON,
        )
        db.session.add(order)
        db.session.commit()
        db.session.delete(version)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
        db.session.delete(recipe)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
