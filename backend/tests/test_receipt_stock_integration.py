import pytest
from decimal import Decimal
from uuid import uuid4

from app.services import stock_service
from app.services.seed_service import ensure_base_data
from app.models.stock import StockBatch


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()
        stock_service.ensure_default_location()


def test_receipt_increases_stock(client, app, auth_headers):
    headers = auth_headers("magasinier")
    from app.extensions import db
    from app.models.reference import RawMaterial
    with app.app_context():
        unit_id = RawMaterial.query.filter_by(reference="M-FAR-001").first().unit_id
        rm = RawMaterial(reference=f"MAT-{uuid4().hex[:8]}", label="Matière test", unit_id=unit_id)
        db.session.add(rm)
        db.session.commit()
        rm_id = rm.id
        supplier_id = db.session.execute(db.text("SELECT id FROM suppliers WHERE code='F-001'")).scalar()
    po = client.post("/api/v1/purchase-orders", json={
        "supplier_id": supplier_id,
        "items": [{"raw_material_id": rm_id, "quantity": 10, "unit_price": 900}],
    }, headers=headers).get_json()
    po_id = po["id"]
    # L'envoi (purchase.validate) est réservé au directeur (admin exclu — M4, §7/§23).
    directeur = client.post("/api/v1/auth/login", json={"identifier": "directeur", "password": "Directeur@123456"}).get_json()["access_token"]
    AH = {"Authorization": f"Bearer {directeur}"}
    client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=AH)
    po_item_id = client.get(f"/api/v1/purchase-orders/{po_id}", headers=headers).get_json()["items"][0]["id"]
    receipt = client.post("/api/v1/goods-receipts", json={
        "purchase_order_id": po_id,
        "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 10}],
    }, headers=headers)
    assert receipt.status_code == 201
    receipt_ref = receipt.get_json()["reference"]
    with app.app_context():
        assert stock_service.material_stock(rm_id) == Decimal("10")
        batch = StockBatch.query.filter_by(
            material_id=rm_id, external_reference=receipt_ref
        ).first()
        assert batch is not None
        assert batch.external_reference == receipt_ref


def test_receipt_zero_quantity_rejected_422(client, app, auth_headers):
    headers = auth_headers("magasinier")
    from app.extensions import db
    from app.models.reference import RawMaterial
    with app.app_context():
        unit_id = RawMaterial.query.filter_by(reference="M-FAR-001").first().unit_id
        rm = RawMaterial(reference=f"MAT-{uuid4().hex[:8]}", label="Matière test", unit_id=unit_id)
        db.session.add(rm)
        db.session.commit()
        rm_id = rm.id
        supplier_id = db.session.execute(db.text("SELECT id FROM suppliers WHERE code='F-001'")).scalar()
    po = client.post("/api/v1/purchase-orders", json={
        "supplier_id": supplier_id,
        "items": [{"raw_material_id": rm_id, "quantity": 10, "unit_price": 900}],
    }, headers=headers).get_json()
    po_id = po["id"]
    # L'envoi (purchase.validate) est réservé au directeur (admin exclu — M4, §7/§23).
    directeur = client.post("/api/v1/auth/login", json={"identifier": "directeur", "password": "Directeur@123456"}).get_json()["access_token"]
    AH = {"Authorization": f"Bearer {directeur}"}
    client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=AH)
    po_item_id = client.get(f"/api/v1/purchase-orders/{po_id}", headers=headers).get_json()["items"][0]["id"]
    resp = client.post("/api/v1/goods-receipts", json={
        "purchase_order_id": po_id,
        "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 0}],
    }, headers=headers)
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "INVALID_RECEIPT_QUANTITY"
    with app.app_context():
        assert stock_service.material_stock(rm_id) == Decimal("0")
