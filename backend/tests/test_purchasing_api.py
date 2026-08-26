import pytest

from app.extensions import db
from app.models.reference import RawMaterial
from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def _helper(client, app):
    with app.app_context():
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        supplier = db.session.execute(
            db.text("SELECT id FROM suppliers WHERE code = 'F-001'")
        ).scalar()
    return rm.id, supplier


def _create_po(client, app, headers):
    rm_id, supplier_id = _helper(client, app)
    resp = client.post(
        "/api/v1/purchase-orders",
        json={
            "supplier_id": supplier_id,
            "comment": "Commande test",
            "items": [{"raw_material_id": rm_id, "quantity": 10, "unit_price": 900}],
        },
        headers=headers,
    )
    return resp


def _get_po_item_id(client, app, po_id, headers):
    po = client.get(f"/api/v1/purchase-orders/{po_id}", headers=headers).get_json()
    return po["items"][0]["id"]


def test_suppliers_require_auth(client):
    assert client.get("/api/v1/suppliers").status_code == 401


def test_operator_cannot_create_supplier(client, auth_headers):
    resp = client.post(
        "/api/v1/suppliers",
        json={"code": "F-X", "name": "X"},
        headers=auth_headers("operateur"),
    )
    assert resp.status_code == 403


def test_supplier_duplicate_conflict(client, app, auth_headers):
    headers = auth_headers("magasinier")
    resp = client.post(
        "/api/v1/suppliers",
        json={"code": "F-001", "name": "Doublon"},
        headers=headers,
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "DUPLICATE_SUPPLIER"


def test_supplier_crud_admin(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = client.post(
        "/api/v1/suppliers",
        json={"code": "F-TEST", "name": "Fournisseur test", "email": "t@t.local"},
        headers=headers,
    )
    assert created.status_code == 201
    sid = created.get_json()["id"]
    got = client.get(f"/api/v1/suppliers/{sid}", headers=headers)
    assert got.status_code == 200
    updated = client.put(
        f"/api/v1/suppliers/{sid}", json={"name": "Nouveau nom"}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.get_json()["name"] == "Nouveau nom"


def test_supplier_invalid_email_rejected(client, auth_headers):
    resp = client.post(
        "/api/v1/suppliers",
        json={"code": "F-BAD", "name": "Bad", "email": "not-an-email"},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_magasinier_can_create_supplier(client, auth_headers):
    resp = client.post(
        "/api/v1/suppliers",
        json={"code": "F-MG", "name": "Mag"},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 201


def test_create_po_requires_auth(client):
    assert client.post("/api/v1/purchase-orders", json={}).status_code == 401


def test_operator_cannot_create_po(client, auth_headers, app):
    resp = _create_po(client, app, auth_headers("operateur"))
    assert resp.status_code == 403


def test_magasinier_cannot_send_po(client, app, auth_headers):
    created = _create_po(client, app, auth_headers("magasinier"))
    assert created.status_code == 201
    po_id = created.get_json()["id"]
    send = client.post(
        f"/api/v1/purchase-orders/{po_id}/send", headers=auth_headers("magasinier")
    )
    assert send.status_code == 403


def test_create_po_and_list(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers)
    assert created.status_code == 201
    body = created.get_json()
    assert body["status"] == "draft"
    po_id = body["id"]
    got = client.get(f"/api/v1/purchase-orders/{po_id}", headers=auth_headers("resp_prod"))
    assert got.status_code == 200
    assert len(got.get_json()["items"]) == 1
    listed = client.get("/api/v1/purchase-orders", headers=auth_headers("resp_prod"))
    assert listed.status_code == 200
    assert listed.get_json()["total"] >= 1


def test_po_unknown_supplier_rejected(client, auth_headers):
    resp = client.post(
        "/api/v1/purchase-orders",
        json={
            "supplier_id": 999999,
            "items": [{"raw_material_id": 1, "quantity": 1, "unit_price": 10}],
        },
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "UNKNOWN_SUPPLIER"


def test_po_empty_items_rejected(client, app, auth_headers):
    _, supplier_id = _helper(client, app)
    resp = client.post(
        "/api/v1/purchase-orders",
        json={"supplier_id": supplier_id, "items": []},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 422


def test_po_update_only_draft(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers).get_json()
    po_id = created["id"]
    sent = client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=auth_headers("directeur"))
    assert sent.status_code == 200
    changed = client.put(
        f"/api/v1/purchase-orders/{po_id}", json={"comment": "modif"}, headers=headers
    )
    assert changed.status_code == 409
    assert changed.get_json()["error"]["code"] == "ORDER_NOT_DRAFT"


def test_send_then_receive_updates_status(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers).get_json()
    po_id = created["id"]
    resp = client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=auth_headers("directeur"))
    assert resp.status_code == 200
    po_item_id = _get_po_item_id(client, app, po_id, auth_headers("magasinier"))
    receipt = client.post(
        "/api/v1/goods-receipts",
        json={
            "purchase_order_id": po_id,
            "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 10}],
        },
        headers=auth_headers("magasinier"),
    )
    assert receipt.status_code == 201
    po = client.get(f"/api/v1/purchase-orders/{po_id}", headers=auth_headers("resp_prod")).get_json()
    assert po["purchase_order"]["status"] == "received"
    assert po["purchase_order"]["delivered_qty"] == 10


def test_receipt_exceeding_order_rejected(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers).get_json()
    po_id = created["id"]
    client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=auth_headers("directeur"))
    po_item_id = _get_po_item_id(client, app, po_id, auth_headers("magasinier"))
    receipt = client.post(
        "/api/v1/goods-receipts",
        json={
            "purchase_order_id": po_id,
            "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 999}],
        },
        headers=auth_headers("magasinier"),
    )
    assert receipt.status_code == 422
    assert receipt.get_json()["error"]["code"] == "RECEIPT_EXCEEDS_ORDER"


def test_receipt_on_draft_order_rejected(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers).get_json()
    po_id = created["id"]
    po_item_id = _get_po_item_id(client, app, po_id, auth_headers("magasinier"))
    receipt = client.post(
        "/api/v1/goods-receipts",
        json={
            "purchase_order_id": po_id,
            "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 1}],
        },
        headers=auth_headers("magasinier"),
    )
    assert receipt.status_code == 409
    assert receipt.get_json()["error"]["code"] == "ORDER_NOT_RECEIVABLE"


def test_receipt_list_and_get(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers).get_json()
    po_id = created["id"]
    client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=auth_headers("directeur"))
    po_item_id = _get_po_item_id(client, app, po_id, auth_headers("magasinier"))
    receipt = client.post(
        "/api/v1/goods-receipts",
        json={
            "purchase_order_id": po_id,
            "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 5}],
        },
        headers=auth_headers("magasinier"),
    ).get_json()
    rid = receipt["id"]
    got = client.get(f"/api/v1/goods-receipts/{rid}", headers=auth_headers("magasinier"))
    assert got.status_code == 200
    assert got.get_json()["items"][0]["quantity_received"] == 5
    listed = client.get(
        f"/api/v1/goods-receipts?purchase_order_id={po_id}", headers=auth_headers("magasinier")
    )
    assert listed.status_code == 200
    assert listed.get_json()["total"] == 1


def test_partial_receipt_keeps_po_sent(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers).get_json()
    po_id = created["id"]
    client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=auth_headers("directeur"))
    po_item_id = _get_po_item_id(client, app, po_id, auth_headers("magasinier"))
    client.post(
        "/api/v1/goods-receipts",
        json={
            "purchase_order_id": po_id,
            "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 4}],
        },
        headers=auth_headers("magasinier"),
    )
    po = client.get(f"/api/v1/purchase-orders/{po_id}", headers=auth_headers("resp_prod")).get_json()
    assert po["purchase_order"]["status"] == "sent"
    assert po["purchase_order"]["delivered_qty"] == 4


def test_cancel_po(client, app, auth_headers):
    headers = auth_headers("magasinier")
    created = _create_po(client, app, headers).get_json()
    po_id = created["id"]
    cancelled = client.post(f"/api/v1/purchase-orders/{po_id}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.get_json()["status"] == "cancelled"


def test_reference_generation_is_sequential(client, app, auth_headers):
    """Les références ACH des commandes créées sont séquentielles et uniques."""
    headers = auth_headers("magasinier")
    refs = []
    for _ in range(3):
        created = _create_po(client, app, headers)
        assert created.status_code == 201, created.get_json()
        refs.append(created.get_json()["reference"])

    assert len(set(refs)) == 3
    today = refs[0].split("-")[1]
    assert refs == [f"ACH-{today}-000{i}" for i in range(1, 4)]

    po_id = client.get("/api/v1/purchase-orders", headers=auth_headers("resp_prod")).get_json()["items"][0]["id"]
    client.post(f"/api/v1/purchase-orders/{po_id}/send", headers=auth_headers("directeur"))
    po_item_id = _get_po_item_id(client, app, po_id, headers)
    receipt = client.post(
        "/api/v1/goods-receipts",
        json={"purchase_order_id": po_id,
              "items": [{"purchase_order_item_id": po_item_id, "quantity_received": 1}]},
        headers=headers,
    )
    assert receipt.status_code == 201, receipt.get_json()
    assert receipt.get_json()["reference"].startswith("REC-")