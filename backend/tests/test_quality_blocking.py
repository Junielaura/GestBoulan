import pytest
from decimal import Decimal

from app.extensions import db
from app.models.production import ProductionOrder, ProductionOrderStatus, WorkCenter
from app.models.recipe import Recipe
from app.models.reference import Product, RawMaterial
from app.models.quality import QualityControl, QualityCriterion, QualityTargetType, QualityResultStatus
from app.services import stock_service, quality_service


def _recipe_and_wc(client):
    with client.application.app_context():
        recipe = db.session.query(Recipe).filter_by(code="R-PAIN-001").first()
        product = db.session.query(Product).filter_by(reference="P-PAIN-001").first()
        wc = db.session.query(WorkCenter).filter_by(code="WC-CUISSON-01").first()
        return recipe.id, product.id, wc.id


def _rm(client, ref):
    with client.application.app_context():
        return db.session.query(RawMaterial).filter_by(reference=ref).first().id


def _stock_in(client, rm_ref, qty):
    with client.application.app_context():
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


def _build_produced_batch(client, auth_headers):
    recipe_id, product_id, wc_id = _recipe_and_wc(client)
    for ref, qty in [("M-FAR-001", 50), ("M-SEL-001", 5), ("M-SUC-001", 5), ("M-LEV-001", 5), ("M-LAI-001", 30)]:
        _stock_in(client, ref, qty)

    auth = auth_headers("resp_prod")
    payload = {"product_id": product_id, "recipe_id": recipe_id, "qty_prevue": 100,
               "work_center_id": wc_id, "date_planifiee": "2026-08-20"}
    base = "/api/v1/production/orders"
    oid = client.post(base, json=payload, headers=auth).get_json()["id"]
    assert client.post(f"{base}/{oid}/plan", headers=auth, json={"date_planifiee": "2026-08-20", "work_center_id": wc_id}).status_code == 200
    assert client.post(f"{base}/{oid}/validate", headers=auth).status_code == 200
    assert client.post(f"{base}/{oid}/prepare", headers=auth).status_code == 200
    assert client.post(f"{base}/{oid}/start", headers=auth).status_code == 200
    op = auth_headers("operateur")
    assert client.post(f"{base}/{oid}/consume", headers=op, json={"items": [{"raw_material_id": _rm(client, "M-FAR-001"), "qty": "30"}]}).status_code == 200
    assert client.post(f"{base}/{oid}/produce", headers=op, json={"items": [{"product_id": product_id, "qty": "100"}]}).status_code == 200

    with client.application.app_context():
        order = db.session.get(ProductionOrder, oid)
        batch_id = next((o.batch_id for o in order.outputs if o.batch_id is not None), None)
        assert batch_id is not None, "Aucun lot produit"
    return batch_id, product_id


def _create_control_with_results(client, batch_id, results):
    with client.application.app_context():
        crit = db.session.query(QualityCriterion).filter_by(target_type=QualityTargetType.BATCH).first()
        if crit is None:
            from app.models.quality import (
                QualityCriterionCategory, QualityCriterionType,
            )
            crit = QualityCriterion(
                code="QC-TEST-001", label="Test aspect",
                target_type=QualityTargetType.BATCH,
                category=QualityCriterionCategory.APPEARANCE,
                criterion_type=QualityCriterionType.BOOLEAN,
            )
            db.session.add(crit)
            db.session.commit()
        ctl = quality_service.create_control({
            "target_type": "BATCH", "batch_id": batch_id, "criterion_ids": [crit.id],
        })
        for res in results:
            quality_service.record_result(ctl.id, {"criterion_id": crit.id, "result": res})
        return ctl.id


def _batch_blocked(client, batch_id):
    with client.application.app_context():
        return db.session.get(stock_service.StockBatch, batch_id).blocked


def test_produce_blocks_finished_batch(client, auth_headers):
    batch_id, _ = _build_produced_batch(client, auth_headers)
    assert _batch_blocked(client, batch_id) is True


def test_finalize_conforme_releases_batch(client, auth_headers):
    batch_id, _ = _build_produced_batch(client, auth_headers)
    assert _batch_blocked(client, batch_id) is True
    ctl_id = _create_control_with_results(client, batch_id, ["CONFORME"])
    with client.application.app_context():
        quality_service.finalize_control(ctl_id)
    assert _batch_blocked(client, batch_id) is False


def test_finalize_non_conforme_blocks_batch(client, auth_headers):
    batch_id, _ = _build_produced_batch(client, auth_headers)
    ctl_id = _create_control_with_results(client, batch_id, ["NON_CONFORME"])
    with client.application.app_context():
        quality_service.finalize_control(ctl_id)
    assert _batch_blocked(client, batch_id) is True


def test_finalize_partiellement_conforme_blocks_batch(client, auth_headers):
    batch_id, _ = _build_produced_batch(client, auth_headers)
    ctl_id = _create_control_with_results(client, batch_id, ["PARTIELLEMENT_CONFORME"])
    with client.application.app_context():
        quality_service.finalize_control(ctl_id)
    assert _batch_blocked(client, batch_id) is True


def test_put_status_conforme_applies_release_via_finalize(client, auth_headers):
    batch_id, _ = _build_produced_batch(client, auth_headers)
    ctl_id = _create_control_with_results(client, batch_id, ["CONFORME"])
    auth = auth_headers("qualite")
    resp = client.put(
        f"/api/v1/quality/controls/{ctl_id}/status",
        headers=auth, json={"status": "CONFORME"},
    )
    assert resp.status_code == 200
    assert resp.get_json()["overall_status"] == "CONFORME"
    assert _batch_blocked(client, batch_id) is False


def test_put_status_invalid_returns_400(client, auth_headers):
    batch_id, _ = _build_produced_batch(client, auth_headers)
    ctl_id = _create_control_with_results(client, batch_id, ["CONFORME"])
    auth = auth_headers("qualite")
    resp = client.put(
        f"/api/v1/quality/controls/{ctl_id}/status",
        headers=auth, json={"status": "DRAFT"},
    )
    assert resp.status_code == 400
    # Le lot reste bloque : le contournement n'est plus possible
    assert _batch_blocked(client, batch_id) is True
