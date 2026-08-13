import pytest
from decimal import Decimal

from app.extensions import db
from app.models.production import ProductionOrder, ProductionOrderStatus, WorkCenter
from app.models.recipe import Recipe
from app.models.reference import Product, RawMaterial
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


def test_create_order_permissions(client, auth_headers):
    recipe_id, product_id, wc_id = _recipe_and_wc(client)
    payload = {"product_id": product_id, "recipe_id": recipe_id, "qty_prevue": 100,
               "work_center_id": wc_id, "date_planifiee": "2026-08-20"}
    r = _create_order(client, auth_headers("magasinier"), payload)
    assert r.status_code == 403
    r = _create_order(client, auth_headers("resp_prod"), payload)
    assert r.status_code == 201
    assert r.get_json()["reference"].startswith("OF-")


def test_validate_requires_permission(client, auth_headers):
    recipe_id, product_id, wc_id = _recipe_and_wc(client)
    payload = {"product_id": product_id, "recipe_id": recipe_id, "qty_prevue": 100000,
               "work_center_id": wc_id, "date_planifiee": "2026-08-20"}
    oid = _create_order(client, auth_headers("resp_prod"), payload).get_json()["id"]
    # operateur ne peut pas planifier/valider
    r = client.post(f"/api/v1/production/orders/{oid}/plan", headers=auth_headers("operateur"), json={"date_planifiee": "2026-08-20", "work_center_id": wc_id})
    assert r.status_code == 403
    # resp_prod planifie puis valide (stock insuffisant pour 100000 -> 409)
    client.post(f"/api/v1/production/orders/{oid}/plan", headers=auth_headers("resp_prod"), json={"date_planifiee": "2026-08-20", "work_center_id": wc_id})
    r = client.post(f"/api/v1/production/orders/{oid}/validate", headers=auth_headers("resp_prod"))
    assert r.status_code == 409


def test_full_lifecycle_api(client, auth_headers):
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

    # operateur peut consommer/produire
    op = auth_headers("operateur")
    r = client.post(f"/api/v1/production/orders/{oid}/consume", headers=op, json={"items": [{"raw_material_id": _rm(client, "M-FAR-001"), "qty": "30"}]})
    assert r.status_code == 200
    r = client.post(f"/api/v1/production/orders/{oid}/produce", headers=op, json={"items": [{"product_id": product_id, "qty": "100"}]})
    assert r.status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/to-quality", headers=op).status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/complete", headers=auth, json={"temps_reel_min": 120}).status_code == 200
    assert client.post(f"/api/v1/production/orders/{oid}/release", headers=auth).status_code == 200

    with client.application.app_context():
        order = db.session.get(ProductionOrder, oid)
        assert order.status == ProductionOrderStatus.LIBERE
        assert order.qty_produite == Decimal("100")


def test_planning_lists_planned_order(client, auth_headers):
    recipe_id, product_id, wc_id = _recipe_and_wc(client)
    auth = auth_headers("resp_prod")
    oid = _create_order(client, auth, {"product_id": product_id, "recipe_id": recipe_id,
                                       "qty_prevue": 50, "work_center_id": wc_id,
                                       "date_planifiee": "2026-08-20"}).get_json()["id"]
    client.post(f"/api/v1/production/orders/{oid}/plan", headers=auth, json={"date_planifiee": "2026-08-20", "work_center_id": wc_id})
    r = client.get("/api/v1/production/planning?window=month", headers=auth)
    assert r.status_code == 200
    assert any(o["id"] == oid for o in r.get_json()["planning"])


def test_work_center_crud(client, auth_headers):
    auth = auth_headers("resp_prod")
    r = client.post("/api/v1/production/work-centers", headers=auth, json={"code": "WC-TEST-01", "label": "Test"})
    assert r.status_code == 201
    wid = r.get_json()["id"]
    r = client.get(f"/api/v1/production/work-centers/{wid}", headers=auth)
    assert r.status_code == 200
    r = client.put(f"/api/v1/production/work-centers/{wid}", headers=auth, json={"capacity_hours_per_day": 10})
    assert r.status_code == 200 and r.get_json()["capacity_hours_per_day"] == 10


def _rm(client, ref):
    with client.application.app_context():
        return db.session.query(RawMaterial).filter_by(reference=ref).first().id


def test_magasinier_read_only(client, auth_headers):
    recipe_id, product_id, wc_id = _recipe_and_wc(client)
    auth = auth_headers("resp_prod")
    mag = auth_headers("magasinier")
    oid = _create_order(client, auth, {"product_id": product_id, "recipe_id": recipe_id,
                                       "qty_prevue": 50, "work_center_id": wc_id,
                                       "date_planifiee": "2026-08-20"}).get_json()["id"]
    r = client.get("/api/v1/production/orders", headers=mag)
    assert r.status_code == 200
    assert any(o["id"] == oid for o in r.get_json()["items"])
    r = client.post(f"/api/v1/production/orders/{oid}/plan", headers=mag,
                    json={"date_planifiee": "2026-08-20", "work_center_id": wc_id})
    assert r.status_code == 403
    r = client.post(f"/api/v1/production/orders/{oid}/validate", headers=mag)
    assert r.status_code == 403
    r = client.post(f"/api/v1/production/orders/{oid}/cancel", headers=mag)
    assert r.status_code == 403
