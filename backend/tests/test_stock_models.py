import pytest
from decimal import Decimal

from app.extensions import db
from app.models.reference import RawMaterial
from app.models.stock import (
    StockAdjustment, StockAdjustmentLine, StockBatch, StockInventory,
    StockInventoryLine, StockLocation, StockMovement, StockMovementType,
)
from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def _make_location(app):
    with app.app_context():
        loc = StockLocation(code="S1", label="Site 1")
        db.session.add(loc)
        db.session.commit()
        return loc.id


def _make_batch(app, material_id, location_id, reference="LOT-TEST-20260812-0001"):
    with app.app_context():
        batch = StockBatch(
            material_id=material_id, location_id=location_id,
            reference=reference, received_at=db.func.now(),
        )
        db.session.add(batch)
        db.session.commit()
        return batch.id


def test_stock_location_unique_code(app):
    with app.app_context():
        db.session.add(StockLocation(code="SAME", label="A"))
        db.session.add(StockLocation(code="SAME", label="B"))
        with pytest.raises(Exception):
            db.session.commit()


def test_stock_movement_quantity_must_be_positive(app):
    with app.app_context():
        loc = StockLocation(code="LQTY", label="Q")
        db.session.add(loc)
        db.session.commit()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        batch = StockBatch(material_id=rm.id, location_id=loc.id, reference="LOT-QTY-1")
        db.session.add(batch)
        db.session.commit()
        mvt = StockMovement(batch_id=batch.id, direction="in", movement_type=StockMovementType.RECEIPT, quantity=Decimal("0"))
        db.session.add(mvt)
        with pytest.raises(Exception):
            db.session.commit()


def test_stock_movement_negative_unit_cost_rejected(app):
    with app.app_context():
        loc = StockLocation(code="LCOST", label="C")
        db.session.add(loc)
        db.session.commit()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        batch = StockBatch(material_id=rm.id, location_id=loc.id, reference="LOT-COST-1")
        db.session.add(batch)
        db.session.commit()
        mvt = StockMovement(batch_id=batch.id, direction="in", movement_type=StockMovementType.RECEIPT, quantity=Decimal("1"), unit_cost=Decimal("-1"))
        db.session.add(mvt)
        with pytest.raises(Exception):
            db.session.commit()