import pytest
from decimal import Decimal
from uuid import uuid4

from app.extensions import db
from app.models.reference import RawMaterial
from app.models.stock import StockBatch, StockLocation
from app.services import stock_service
from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()
        stock_service.ensure_default_location()


def _material_id(app):
    with app.app_context():
        return RawMaterial.query.filter_by(reference="M-FAR-001").first().id


def _default_location_id(app):
    with app.app_context():
        return stock_service.ensure_default_location().id


def _unique_location_id(app):
    with app.app_context():
        code = f"LOC-{uuid4().hex[:8]}"
        loc = StockLocation(code=code, label="Emplacement test")
        db.session.add(loc)
        db.session.commit()
        return loc.id


def test_unauthenticated_denied(client):
    assert client.get("/api/v1/stock/materials").status_code == 401
    assert client.get("/api/v1/stock/batches").status_code == 401


def test_operator_forbidden_stock_write(client, app, auth_headers):
    r = client.post("/api/v1/stock/batches", json={
        "material_id": _material_id(app), "location_id": _default_location_id(app),
    }, headers=auth_headers("operateur"))
    assert r.status_code == 403


def test_magasinier_create_batch_and_list(app, client, auth_headers):
    headers = auth_headers("magasinier")
    mid = _material_id(app); loc_id = _unique_location_id(app)
    r = client.post("/api/v1/stock/batches", json={"material_id": mid, "location_id": loc_id}, headers=headers)
    assert r.status_code == 201
    ref = r.get_json()["reference"]
    assert ref.startswith("LOT-")
    listed = client.get(f"/api/v1/stock/batches?material_id={mid}", headers=headers)
    assert listed.status_code == 200
    assert listed.get_json()["total"] >= 1


def test_adjustment_validate_updates_stock(app, client, auth_headers):
    headers = auth_headers("magasinier")
    mid = _material_id(app); loc_id = _unique_location_id(app)
    # entrée via réception directe au service pour amorcer un solde
    with app.app_context():
        stock_service.receive_stock_from_receipt(
            receipt_id=1, reference="REC-SEED",
            items=[{"material_id": mid, "quantity": Decimal("10"), "unit_cost": Decimal("900")}],
            location_id=loc_id,
        )
        batch = StockBatch.query.filter_by(material_id=mid, location_id=loc_id).first()
        batch_id = batch.id
    adj = client.post("/api/v1/stock/adjustments", json={
        "reason": "perte",
        "lines": [{"batch_id": batch_id, "direction": "out", "quantity": 3}],
    }, headers=headers)
    assert adj.status_code == 201
    adj_id = adj.get_json()["id"]
    val = client.post(f"/api/v1/stock/adjustments/{adj_id}/validate", headers=headers)
    assert val.status_code == 200
    with app.app_context():
        assert stock_service.material_stock(mid, loc_id) == Decimal("7")


def test_inventory_validate_reflects_variance(app, client, auth_headers):
    headers = auth_headers("magasinier")
    mid = _material_id(app); loc_id = _unique_location_id(app)
    with app.app_context():
        stock_service.receive_stock_from_receipt(
            receipt_id=2, reference="REC-INV",
            items=[{"material_id": mid, "quantity": Decimal("10"), "unit_cost": Decimal("900")}],
            location_id=loc_id,
        )
        batch = StockBatch.query.filter_by(material_id=mid, location_id=loc_id).first()
        batch_id = batch.id
    inv = client.post("/api/v1/stock/inventories", json={"location_id": loc_id}, headers=headers)
    assert inv.status_code == 201
    inv_id = inv.get_json()["id"]
    comp = client.post(f"/api/v1/stock/inventories/{inv_id}/complete", json={
        "lines": [{"batch_id": batch_id, "counted_quantity": 8}],
    }, headers=headers)
    assert comp.status_code == 200
    val = client.post(f"/api/v1/stock/inventories/{inv_id}/validate", headers=headers)
    assert val.status_code == 200
    with app.app_context():
        assert stock_service.material_stock(mid, loc_id) == Decimal("8")


def test_movements_list_endpoint(app, client, auth_headers):
    headers = auth_headers("magasinier")
    mid = _material_id(app); loc_id = _unique_location_id(app)
    with app.app_context():
        stock_service.receive_stock_from_receipt(
            receipt_id=3, reference="REC-MVT",
            items=[{"material_id": mid, "quantity": Decimal("5"), "unit_cost": Decimal("900")}],
            location_id=loc_id,
        )
        batch = StockBatch.query.filter_by(material_id=mid, location_id=loc_id).first()
        batch_id = batch.id
    # Liste globale des mouvements (filtrée par batch)
    r = client.get(f"/api/v1/stock/movements?batch_id={batch_id}", headers=headers)
    assert r.status_code == 200
    body = r.get_json()
    assert body["total"] >= 1
    assert body["items"][0]["batch_id"] == batch_id
    # Filtre par type de mouvement
    r_type = client.get("/api/v1/stock/movements?type=receipt", headers=headers)
    assert r_type.status_code == 200
    for mvt in r_type.get_json()["items"]:
        assert mvt["movement_type"] == "receipt"
    # Refus sans authentification
    assert client.get("/api/v1/stock/movements").status_code == 401
