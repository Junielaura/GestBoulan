import threading
import pytest
from decimal import Decimal
from uuid import uuid4

from app.extensions import db
from app.models.reference import RawMaterial
from app.models.stock import AdjustmentStatus, StockBatch, StockLocation
from app.services import stock_service
from app.services.seed_service import ensure_base_data
from app.errors.exceptions import ConflictError


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()
        stock_service.ensure_default_location()


def test_concurrent_out_only_one_succeeds(app):
    ctx = app.app_context()
    ctx.push()
    try:
        loc = StockLocation(code=f"LOC-{uuid4().hex[:8]}", label="Emplacement concurrence")
        db.session.add(loc)
        db.session.commit()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        stock_service.receive_stock_from_receipt(
            receipt_id=1, reference="REC-CONC",
            items=[{"material_id": rm.id, "quantity": Decimal("5"), "unit_cost": Decimal("900")}],
            location_id=loc.id,
        )
        batch = StockBatch.query.filter_by(material_id=rm.id, location_id=loc.id).first()
        adj_ids = [_create_adjustment(app, batch.id, Decimal("5")) for _ in range(2)]
        results = []

        def _try_validate(adjustment_id):
            thread_ctx = app.app_context()
            thread_ctx.push()
            try:
                stock_service.adjust_validate(adjustment_id)
                results.append("ok")
            except ConflictError as e:
                results.append(str(e.code))
            finally:
                db.session.remove()
                thread_ctx.pop()

        t1 = threading.Thread(target=_try_validate, args=(adj_ids[0],))
        t2 = threading.Thread(target=_try_validate, args=(adj_ids[1],))
        t1.start(); t2.start()
        t1.join(); t2.join()
    finally:
        db.session.remove()
        ctx.pop()
    assert results.count("ok") == 1
    assert results.count("INSUFFICIENT_STOCK") == 1


def _create_adjustment(app, batch_id, qty):
    with app.app_context():
        adj = stock_service.adjust_create({
            "reason": "concurrence",
            "lines": [{"batch_id": batch_id, "direction": "out", "quantity": qty}],
        })
        assert adj.status == AdjustmentStatus.DRAFT
        return adj.id


def test_concurrent_double_validate_same_adjustment_only_once(app):
    ctx = app.app_context()
    ctx.push()
    try:
        loc = StockLocation(code=f"LOC-{uuid4().hex[:8]}", label="Emplacement concurrence")
        db.session.add(loc)
        db.session.commit()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        stock_service.receive_stock_from_receipt(
            receipt_id=1,
            reference="REC-DV",
            items=[{"material_id": rm.id, "quantity": Decimal("5"), "unit_cost": Decimal("900")}],
            location_id=loc.id,
        )
        batch = StockBatch.query.filter_by(material_id=rm.id, location_id=loc.id).first()
        rm_id = rm.id
        loc_id = loc.id
        batch_id = batch.id
        adj = stock_service.adjust_create({
            "reason": "double validation",
            "lines": [{"batch_id": batch_id, "direction": "in", "quantity": Decimal("3")}],
        })
        assert adj.status == AdjustmentStatus.DRAFT
        adj_id = adj.id
        results = []

        def _try_validate(adjustment_id):
            thread_ctx = app.app_context()
            thread_ctx.push()
            try:
                stock_service.adjust_validate(adjustment_id)
                results.append("ok")
            except ConflictError as e:
                results.append(str(e.code))
            finally:
                db.session.remove()
                thread_ctx.pop()

        t1 = threading.Thread(target=_try_validate, args=(adj_id,))
        t2 = threading.Thread(target=_try_validate, args=(adj_id,))
        t1.start(); t2.start()
        t1.join(); t2.join()
        with app.app_context():
            final_qty = stock_service.material_stock(rm_id, loc_id)
    finally:
        db.session.remove()
        ctx.pop()
    assert results.count("ok") == 1
    assert results.count("ADJUSTMENT_NOT_VALIDATABLE") == 1
    assert final_qty == Decimal("8")


def test_concurrent_batch_references_unique(app):
    with app.app_context():
        loc = StockLocation(code=f"LOC-{uuid4().hex[:8]}", label="Emplacement refs")
        db.session.add(loc)
        db.session.commit()
        loc_id = loc.id
        mid = RawMaterial.query.filter_by(reference="M-FAR-001").first().id
        refs, errors = [], []

        def _create():
            thread_ctx = app.app_context()
            thread_ctx.push()
            try:
                b = stock_service.create_batch(mid, loc_id)
                refs.append(b.reference)
            except Exception as e:  # noqa: BLE001
                errors.append(e)
            finally:
                db.session.remove()
                thread_ctx.pop()

        threads = [threading.Thread(target=_create) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert errors == []
        assert len(refs) == 8
        assert len(set(refs)) == 8
