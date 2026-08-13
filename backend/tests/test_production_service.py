import pytest
from decimal import Decimal

from app.errors.exceptions import ConflictError
from app.extensions import db
from app.models.production import ProductionOrder, ProductionOrderStatus, WorkCenter
from app.models.recipe import Recipe
from app.models.reference import Product, RawMaterial
from app.services import production_service, recipe_service, stock_service


def _ids(app):
    with app.app_context():
        recipe = db.session.query(Recipe).filter_by(code="R-PAIN-001").first()
        product = db.session.query(Product).filter_by(reference="P-PAIN-001").first()
        wc = db.session.query(WorkCenter).filter_by(code="WC-CUISSON-01").first()
        return recipe.id, recipe.current_version().id, product.id, wc.id


def _rm_id(app, ref):
    with app.app_context():
        return db.session.query(RawMaterial).filter_by(reference=ref).first().id


def _stock_in(app, rm_ref, qty):
    with app.app_context():
        rm = db.session.query(RawMaterial).filter_by(reference=rm_ref).first()
        batch = stock_service.create_batch(
            material_id=rm.id, location_id=stock_service._default_location_id(),
            external_reference=f"SEED-{rm_ref}", commit=False,
        )
        stock_service._insert_movement(
            batch.id, stock_service.StockMovementDirection.IN,
            stock_service.StockMovementType.RECEIPT, Decimal(str(qty)), reference="seed",
        )
        db.session.commit()
        return batch.id


def _create_order(app, qty_prevue=100):
    recipe_id, _v, product_id, wc_id = _ids(app)
    with app.app_context():
        order = production_service.create_production_order({
            "product_id": product_id, "recipe_id": recipe_id,
            "qty_prevue": qty_prevue, "work_center_id": wc_id,
            "date_planifiee": "2026-08-20",
        })
        return order.id


def test_create_freezes_current_version(app):
    recipe_id, version_id, product_id, wc_id = _ids(app)
    oid = _create_order(app)
    with app.app_context():
        order = db.session.get(ProductionOrder, oid)
        assert order.recipe_version_id == version_id
        assert order.status == ProductionOrderStatus.BROUILLON
        assert order.temps_prevu_min is not None


def test_full_lifecycle_with_stock(app):
    # Approvisionner toutes les matieres de R-PAIN-001
    for ref, qty in [("M-FAR-001", 50), ("M-SEL-001", 5), ("M-SUC-001", 5), ("M-LEV-001", 5), ("M-LAI-001", 30)]:
        _stock_in(app, ref, qty)

    oid = _create_order(app)
    farine_id = _rm_id(app, "M-FAR-001")
    product_id = _ids(app)[2]

    with app.app_context():
        before = stock_service.material_stock(farine_id)

        production_service.plan_order(oid)
        production_service.validate_order(oid)
        production_service.prepare_order(oid)
        production_service.start_order(oid)

        # Consommation automatique FEFO de la farine
        needs = recipe_service.compute_requirements(recipe_id=_ids(app)[0], target_qty=100)
        farine_need = next(n for n in needs if n["raw_material_id"] == farine_id)["quantity"]
        production_service.consume(oid, [{"raw_material_id": farine_id, "qty": str(farine_need)}])
        after_consume = stock_service.material_stock(farine_id)
        assert after_consume < before

        # Production du fini
        production_service.produce(oid, [{"product_id": product_id, "qty": "100", "qty_rejetee": "0"}])
        prod_stock = stock_service.product_stock(product_id)
        assert prod_stock > 0

        production_service.to_quality_order(oid)
        production_service.complete_order(oid, {"temps_reel_min": 120})
        production_service.release_order(oid)

        order = db.session.get(ProductionOrder, oid)
        assert order.status == ProductionOrderStatus.LIBERE
        assert order.qty_produite == Decimal("100")
        assert order.rendement == Decimal("100.00")


def test_validate_fails_when_stock_insufficient(app):
    oid = _create_order(app)
    with app.app_context():
        production_service.plan_order(oid)
        with pytest.raises(ConflictError) as exc:
            production_service.validate_order(oid)
        assert exc.value.code == "INSUFFICIENT_STOCK"


def test_consume_requires_in_production(app):
    oid = _create_order(app)
    farine_id = _rm_id(app, "M-FAR-001")
    with app.app_context():
        with pytest.raises(ConflictError) as exc:
            production_service.consume(oid, [{"raw_material_id": farine_id, "qty": "1"}])
        assert exc.value.code == "ORDER_INVALID_TRANSITION"


def test_cancel_guard_after_preparation(app):
    for ref, qty in [("M-FAR-001", 50), ("M-SEL-001", 5), ("M-SUC-001", 5), ("M-LEV-001", 5), ("M-LAI-001", 30)]:
        _stock_in(app, ref, qty)
    oid = _create_order(app)
    with app.app_context():
        production_service.plan_order(oid)
        production_service.validate_order(oid)
        production_service.prepare_order(oid)
        with pytest.raises(ConflictError) as exc:
            production_service.cancel_order(oid)
        assert exc.value.code == "ORDER_NOT_CANCELLABLE"


def test_concurrent_consume_only_one_succeeds(app):
    """2 OF consomment simultanément le dernier stock de farine : un seul réussit (FOR UPDATE anti-négatif)."""
    import threading

    for ref, qty in [("M-SEL-001", 5), ("M-SUC-001", 5), ("M-LEV-001", 5), ("M-LAI-001", 30)]:
        _stock_in(app, ref, qty)
    farine_id = _rm_id(app, "M-FAR-001")
    recipe_id = _ids(app)[0]
    with app.app_context():
        needs = recipe_service.compute_requirements(recipe_id=recipe_id, target_qty=100)
    farine_need = next(n for n in needs if n["raw_material_id"] == farine_id)["quantity"]
    _stock_in(app, "M-FAR-001", float(farine_need))

    def _run(oid, results, lock):
        with app.app_context():
            production_service.plan_order(oid)
            production_service.validate_order(oid)
            production_service.prepare_order(oid)
            production_service.start_order(oid)
            try:
                production_service.consume(oid, [{"raw_material_id": farine_id, "qty": str(farine_need)}])
                with lock:
                    results.append("ok")
            except ConflictError as e:
                with lock:
                    results.append(str(e.code))

    oid1 = _create_order(app)
    oid2 = _create_order(app)
    results, lock = [], threading.Lock()
    t1 = threading.Thread(target=_run, args=(oid1, results, lock))
    t2 = threading.Thread(target=_run, args=(oid2, results, lock))
    t1.start(); t2.start(); t1.join(); t2.join()

    assert results.count("ok") == 1
    assert results.count("INSUFFICIENT_STOCK") == 1
    with app.app_context():
        assert stock_service.material_stock(farine_id) == Decimal("0")


def test_alerts_missing_material_and_late(app):
    oid = _create_order(app)
    with app.app_context():
        production_service.plan_order(oid)
        alerts = production_service.alerts(window="month")
        order_alerts = next(a for a in alerts if a["order_id"] == oid)
        types = {a["type"] for a in order_alerts["alerts"]}
        assert "ALERT_MISSING_MATERIAL" in types


def test_planning_window_month_lists_order(app):
    oid = _create_order(app)
    with app.app_context():
        production_service.plan_order(oid)
        planning = production_service.planning(window="month")
        assert any(o["id"] == oid for o in planning)
