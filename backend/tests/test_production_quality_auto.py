import pytest
from decimal import Decimal

from app.extensions import db
from app.models.production import ProductionOrder, ProductionOrderStatus, WorkCenter
from app.models.recipe import Recipe
from app.models.reference import Product, RawMaterial
from app.models.quality import QualityControl
from app.services import stock_service


def _recipe_and_wc(client):
    with client.application.app_context():
        recipe = db.session.query(Recipe).filter_by(code="R-PAIN-001").first()
        product = db.session.query(Product).filter_by(reference="P-PAIN-001").first()
        wc = db.session.query(WorkCenter).filter_by(code="WC-CUISSON-01").first()
        return recipe.id, product.id, wc.id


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


def _create_order(client, auth, payload):
    return client.post("/api/v1/production/orders", json=payload, headers=auth)


def test_to_quality_creates_quality_control(client, auth_headers):
    recipe_id, product_id, wc_id = _recipe_and_wc(client)
    for ref, qty in [("M-FAR-001", 50), ("M-SEL-001", 5), ("M-SUC-001", 5), ("M-LEV-001", 5), ("M-LAI-001", 30)]:
        _stock_in(client, ref, qty)

    auth = auth_headers("resp_prod")
    payload = {"product_id": product_id, "recipe_id": recipe_id, "qty_prevue": 100,
               "work_center_id": wc_id, "date_planifiee": "2026-08-20"}
    oid = _create_order(client, auth, payload).get_json()["id"]
    assert client.post(f"/api/v1/production/orders/{oid}/plan", headers=auth, json={"date_planifiee": "2026-08-20", "work_center_id": wc_id}).status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/validate", headers=auth).status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/prepare", headers=auth).status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/start", headers=auth).status_code == 200
    op = auth_headers("operateur")
    assert client.post(f"/api/v1/production/orders/{oid}/consume", headers=op, json={"items": [{"raw_material_id": _rm(client, "M-FAR-001"), "qty": "30"}]}).status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/produce", headers=op, json={"items": [{"product_id": product_id, "qty": "100"}]}).status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/to-quality", headers=op).status_code == 200

    with client.application.app_context():
        order = db.session.get(ProductionOrder, oid)
        produced_batch_ids = {o.batch_id for o in order.outputs if o.batch_id is not None}
        assert produced_batch_ids, "Aucun lot produit"
        controls = QualityControl.query.filter(
            QualityControl.batch_id.in_(produced_batch_ids)
        ).all()
        assert len(controls) >= 1


def _rm(client, ref):
    with client.application.app_context():
        return db.session.query(RawMaterial).filter_by(reference=ref).first().id
