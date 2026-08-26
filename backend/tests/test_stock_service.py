import pytest
from uuid import uuid4
from decimal import Decimal

from app.extensions import db
from app.errors.exceptions import ConflictError
from app.models.reference import RawMaterial
from app.models.stock import (
    StockBatch, StockLocation, StockMovement, StockMovementDirection,
    StockMovementType, StockAdjustment, StockAdjustmentLine, AdjustmentStatus,
    StockInventory, InventoryStatus,
)
from app.services import stock_service
from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()
        stock_service.ensure_default_location()


def _location(app):
    with app.app_context():
        loc = stock_service.ensure_default_location()
        return loc.id


def _unique_location(app):
    with app.app_context():
        code = f"LOC-{uuid4().hex[:8]}"
        loc = StockLocation(code=code, label="Emplacement test")
        db.session.add(loc)
        db.session.commit()
        return loc.id


def _material(app):
    with app.app_context():
        return RawMaterial.query.filter_by(reference="M-FAR-001").first().id


def _first_batch_id(app, mid, loc_id):
    with app.app_context():
        return StockBatch.query.filter_by(material_id=mid, location_id=loc_id).first().id


def _receive(app, mid, quantity, loc_id, reference="REC-TEST", unit_cost=Decimal("900")):
    return stock_service.receive_stock_from_receipt(
        receipt_id=1,
        reference=reference,
        items=[{"material_id": mid, "quantity": Decimal(quantity), "unit_cost": Decimal(unit_cost)}],
        location_id=loc_id,
    )


# ---------------------------------------------------------------------------
# Emplacement par défaut
# ---------------------------------------------------------------------------

def test_default_location_created(app):
    with app.app_context():
        loc = stock_service.ensure_default_location()
        assert loc.code == "DEFAULT"


def test_ensure_default_location_no_premature_commit(app):
    with app.app_context():
        default = StockLocation.query.filter_by(code="DEFAULT").first()
        assert default is not None
        tmp_code = f"TMP-{uuid4().hex[:8]}"
        default.code = tmp_code
        db.session.commit()
    try:
        ensure_default_location = stock_service.ensure_default_location
        with app.app_context():
            loc2 = StockLocation(code=f"LOC-{uuid4().hex[:8]}", label="Emplacement pre-commit")
            db.session.add(loc2)
            db.session.flush()
            assert ensure_default_location().code == "DEFAULT"
            db.session.rollback()
            db.session.expire_all()
            assert StockLocation.query.filter_by(code="DEFAULT").first() is None
            assert StockLocation.query.filter_by(code=loc2.code).first() is None
    finally:
        with app.app_context():
            old = StockLocation.query.filter_by(code=tmp_code).first()
            if old:
                old.code = "DEFAULT"
                db.session.commit()


# ---------------------------------------------------------------------------
# Entrée / réception + solde
# ---------------------------------------------------------------------------

def test_receive_creates_batch_and_movement(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        movements = _receive(app, mid, Decimal("10"), loc_id)
        assert len(movements) == 1
        batch = StockBatch.query.filter_by(material_id=mid, location_id=loc_id).first()
        assert batch is not None
        assert batch.reference.startswith("LOT-")
        assert stock_service.material_stock(mid, loc_id) == Decimal("10")


def test_batch_qty_sums_signed(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        _receive(app, mid, Decimal("10"), loc_id)
        batch_id = _first_batch_id(app, mid, loc_id)
        assert stock_service.batch_qty(batch_id) == Decimal("10")


def test_material_available(app):
    with app.app_context():
        loc_id = _unique_location(app)
        unit_id = RawMaterial.query.filter_by(reference="M-FAR-001").first().unit_id
        rm = RawMaterial(reference=f"MAT-{uuid4().hex[:8]}", label="Matière test", unit_id=unit_id)
        db.session.add(rm)
        db.session.commit()
        _receive(app, rm.id, Decimal("7"), loc_id)
        assert stock_service.material_available(rm.id) == Decimal("7")


# ---------------------------------------------------------------------------
# Ajustement : anti-négatif + sortie autorisée
# ---------------------------------------------------------------------------

def test_out_within_balance_succeeds(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        _receive(app, mid, Decimal("5"), loc_id)
        batch_id = _first_batch_id(app, mid, loc_id)
        adj = stock_service.adjust_create({
            "reason": "Sortie en stock disponible",
            "lines": [{"batch_id": batch_id, "direction": "out", "quantity": Decimal("3")}],
        })
        validated = stock_service.adjust_validate(adj.id)
        assert validated.status == AdjustmentStatus.VALIDATED
        assert stock_service.batch_qty(batch_id) == Decimal("2")
        assert stock_service.material_stock(mid, loc_id) == Decimal("2")


def test_out_exceeding_stock_rejected(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        _receive(app, mid, Decimal("5"), loc_id, reference="REC-A")
        batch_id = _first_batch_id(app, mid, loc_id)
        adj = stock_service.adjust_create({
            "reason": "Sortie impossible",
            "lines": [{"batch_id": batch_id, "direction": "out", "quantity": Decimal("99")}],
        })
        with pytest.raises(ConflictError) as excinfo:
            stock_service.adjust_validate(adj.id)
        assert excinfo.value.code == "INSUFFICIENT_STOCK"
        assert stock_service.batch_qty(batch_id) == Decimal("5")
        assert stock_service.material_stock(mid, loc_id) == Decimal("5")


def test_adjust_in_line_adds_stock(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        _receive(app, mid, Decimal("5"), loc_id)
        batch_id = _first_batch_id(app, mid, loc_id)
        adj = stock_service.adjust_create({
            "reason": "Ajustement positif",
            "lines": [{"batch_id": batch_id, "direction": "in", "quantity": Decimal("4")}],
        })
        stock_service.adjust_validate(adj.id)
        assert stock_service.batch_qty(batch_id) == Decimal("9")


def test_adjust_cancel(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        _receive(app, mid, Decimal("5"), loc_id)
        batch_id = _first_batch_id(app, mid, loc_id)
        adj = stock_service.adjust_create({
            "reason": "À annuler",
            "lines": [{"batch_id": batch_id, "direction": "out", "quantity": Decimal("1")}],
        })
        cancelled = stock_service.adjust_cancel(adj.id)
        assert cancelled.status == AdjustmentStatus.CANCELLED
        assert stock_service.batch_qty(batch_id) == Decimal("5")


# ---------------------------------------------------------------------------
# Inventaire : création, saisie des quantités, validation des écarts
# ---------------------------------------------------------------------------

def test_inventory_create_complete_validate(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        _receive(app, mid, Decimal("10"), loc_id)
        batch_id = _first_batch_id(app, mid, loc_id)
        inv = stock_service.inventory_create(loc_id)
        assert inv.status == InventoryStatus.DRAFT
        assert len(inv.lines) == 1
        assert inv.lines[0].book_quantity == Decimal("10")
        completed = stock_service.inventory_complete(
            inv.id, [{"batch_id": batch_id, "counted_quantity": Decimal("8")}]
        )
        assert completed.status == InventoryStatus.COMPLETE
        validated = stock_service.inventory_validate(completed.id)
        assert validated.status == InventoryStatus.VALIDATED
        assert stock_service.batch_qty(batch_id) == Decimal("8")


# ---------------------------------------------------------------------------
# Création de lots : dédup conformément à la contrainte unique
# ---------------------------------------------------------------------------

def test_create_batch_dedups_on_material_and_external_ref(app):
    with app.app_context():
        loc_a = _unique_location(app)
        loc_b = _unique_location(app)
        mid = _material(app)
        batch_a = stock_service.create_batch(mid, loc_a, external_reference="EXT-DEDUP")
        batch_b = stock_service.create_batch(mid, loc_b, external_reference="EXT-DEDUP")
        assert batch_a.id == batch_b.id


def test_create_batch_without_external_ref_allows_multiple(app):
    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
        batch_a = stock_service.create_batch(mid, loc_id)
        batch_b = stock_service.create_batch(mid, loc_id)
        assert batch_a.id != batch_b.id
        assert batch_a.external_reference is None
        assert batch_b.external_reference is None


# ---------------------------------------------------------------------------
# Lots FEFO
# ---------------------------------------------------------------------------

def test_fefo_lots_order_by_expiry(app):
    with app.app_context():
        loc_id = _unique_location(app)
        unit_id = RawMaterial.query.filter_by(reference="M-FAR-001").first().unit_id
        rm = RawMaterial(reference=f"MAT-{uuid4().hex[:8]}", label="Matière test", unit_id=unit_id)
        db.session.add(rm)
        db.session.commit()
        mid = rm.id
        batch_old = stock_service.create_batch(
            mid, loc_id, expiry_date="2027-01-01", external_reference="EXT-OLD"
        )
        batch_new = stock_service.create_batch(
            mid, loc_id, expiry_date="2028-01-01", external_reference="EXT-NEW"
        )
        lots = stock_service.fefo_lots(mid)
        for b, _q in lots:
            db.session.refresh(b)
        batch_ids = [b.id for b, _q in lots]
        assert batch_ids == [batch_old.id, batch_new.id]


def test_receive_rejects_non_positive_quantity(app):
    from app.errors.exceptions import ValidationError

    with app.app_context():
        loc_id = _unique_location(app)
        mid = _material(app)
    with pytest.raises(ValidationError):
        stock_service.receive_stock_from_receipt(
            receipt_id=1,
            reference="REC-NEG",
            items=[{"material_id": mid, "quantity": Decimal("-5"), "unit_cost": Decimal("900")}],
            location_id=loc_id,
        )
