import pytest

from app.errors.exceptions import ValidationError
from app.services import sales_service


def _auth(client):
    # Le commercial détient l'intégralité du cycle de vie ventes/livraisons
    # (création, validation, réservation, préparation, expédition, annulation).
    # L'admin ne peut pas valider (ségrégation des tâches, §7/§23 — voir M4).
    r = client.post("/api/v1/auth/login", json={"identifier": "commercial", "password": "Commercial@123456"})
    assert r.status_code == 200
    token = r.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_customer_invalid_enum_raises_validation_error(app):
    with app.app_context():
        with pytest.raises(ValidationError) as exc_info:
            sales_service.create_customer({
                "code": "CLI3", "name": "Client Trois",
                "customer_type": "bogus", "status": "actif",
            })
        assert exc_info.value.code == "INVALID_CUSTOMER_TYPE"


def test_create_customer_with_lowercase_enums(client):
    headers = _auth(client)
    resp = client.post("/api/v1/sales/customers", headers=headers, json={
        "code": "CLI2", "name": "Client Deux",
        "customer_type": "grossiste", "status": "actif",
    })
    assert resp.status_code == 201, resp.get_json()
    body = resp.get_json()
    assert body["customer_type"] == "grossiste"
    assert body["status"] == "actif"


def test_list_order_deliveries_endpoint(client):
    headers = _auth(client)
    # créer un client
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "CLI1", "name": "Client Un", "status": "actif"})
    assert cust.status_code == 201, cust.get_json()
    customer_id = cust.get_json()["id"]

    # créer une commande
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": customer_id, "status": "draft"})
    assert so.status_code == 201, so.get_json()
    order_id = so.get_json()["id"]

    # la liste des livraisons d'une commande sans livraison → liste vide
    resp = client.get(f"/api/v1/sales/orders/{order_id}/deliveries", headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()["items"] == []


def test_full_order_status_flow(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "CLI3", "name": "Client Trois"}).get_json()
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": c["id"]}).get_json()
    order_id = so["id"]
    assert client.post(f"/api/v1/sales/orders/{order_id}/validate", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/reserve", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/prepare", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/ready", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/ship", headers=headers).status_code == 200
    final = client.get(f"/api/v1/sales/orders/{order_id}", headers=headers).get_json()
    assert final["status"] == "shipped"


def test_sales_order_status_not_settable_via_put(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "SM-01", "name": "Client"}).get_json()
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": c["id"]}).get_json()
    resp = client.put(f"/api/v1/sales/orders/{so['id']}", headers=headers,
                      json={"status": "validated"})
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "STATUS_NOT_DIRECTLY_SETTABLE"


def test_sales_order_not_editable_after_draft(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "SM-02", "name": "Client"}).get_json()
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": c["id"]}).get_json()
    client.post(f"/api/v1/sales/orders/{so['id']}/validate", headers=headers)
    resp = client.put(f"/api/v1/sales/orders/{so['id']}", headers=headers,
                      json={"notes": "modif"})
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "ORDER_NOT_EDITABLE"


def test_delivery_cancel_completed_blocked(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "DC-01", "name": "Client"}).get_json()
    d = client.post("/api/v1/sales/deliveries", headers=headers,
                    json={"customer_id": c["id"]}).get_json()
    client.post(f"/api/v1/sales/deliveries/{d['id']}/prepare", headers=headers)
    client.post(f"/api/v1/sales/deliveries/{d['id']}/ship", headers=headers)
    resp = client.post(f"/api/v1/sales/deliveries/{d['id']}/cancel", headers=headers)
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "DELIVERY_NOT_CANCELLABLE"


def test_delivery_status_not_settable_via_put(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "DM-01", "name": "Client"}).get_json()
    d = client.post("/api/v1/sales/deliveries", headers=headers,
                    json={"customer_id": c["id"]}).get_json()
    resp = client.put(f"/api/v1/sales/deliveries/{d['id']}", headers=headers,
                      json={"status": "completed"})
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "STATUS_NOT_DIRECTLY_SETTABLE"


def test_sales_order_creation_is_atomic(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "AT-01", "name": "Client"}).get_json()
    resp = client.post("/api/v1/sales/orders", headers=headers,
                       json={"customer_id": c["id"],
                             "items": [{"product_id": 999999, "quantity": 1, "unit_price": 10}]})
    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "PRODUCT_NOT_FOUND"

    listed = client.get("/api/v1/sales/orders", headers=headers).get_json()
    assert listed["total"] == 0


def test_delivery_creation_is_atomic(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "AT-02", "name": "Client"}).get_json()
    resp = client.post("/api/v1/sales/deliveries", headers=headers,
                       json={"customer_id": c["id"],
                             "items": [{"sales_order_item_id": 999999}]})
    assert resp.status_code == 422

    listed = client.get("/api/v1/sales/deliveries", headers=headers).get_json()
    assert listed["total"] == 0