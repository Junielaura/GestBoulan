"""Audit des opérations ventes (clients, commandes, livraisons)."""
import pytest


@pytest.fixture
def admin_headers(client):
    # Admin : droit de lecture audit + CRUD clients/livraisons, mais PAS
    # sales.validate (ségrégation des tâches, §7/§23 — M4).
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


@pytest.fixture
def commercial_headers(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "commercial", "password": "Commercial@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _audit(client, headers, module, entity_id=None):
    url = f"/api/v1/audit?module={module}"
    if entity_id:
        url += f"&entity_id={entity_id}"
    resp = client.get(url, headers=headers)
    assert resp.status_code == 200
    return resp.get_json()["items"]


def test_customer_create_is_audited(client, admin_headers):
    created = client.post(
        "/api/v1/sales/customers",
        headers=admin_headers,
        json={"code": "AUD-C1", "name": "Client Audit", "status": "actif"},
    )
    assert created.status_code == 201
    customer_id = created.get_json()["id"]

    logs = _audit(client, admin_headers, "customers", customer_id)
    assert any(log["action"] == "create" for log in logs)


def test_customer_update_delete_reactivate_are_audited(client, admin_headers):
    created = client.post(
        "/api/v1/sales/customers",
        headers=admin_headers,
        json={"code": "AUD-C2", "name": "Client", "status": "actif"},
    ).get_json()
    cid = created["id"]

    client.put(f"/api/v1/sales/customers/{cid}", headers=admin_headers,
               json={"name": "Client modifié"})
    client.delete(f"/api/v1/sales/customers/{cid}", headers=admin_headers)
    client.post(f"/api/v1/sales/customers/{cid}/reactivate", headers=admin_headers)

    logs = _audit(client, admin_headers, "customers", cid)
    actions = [log["action"] for log in logs]
    assert "update" in actions
    assert "delete" in actions
    assert "reactivate" in actions


def test_sales_order_operations_are_audited(client, admin_headers, commercial_headers):
    c = client.post("/api/v1/sales/customers", headers=admin_headers,
                    json={"code": "AUD-C3", "name": "Client"}).get_json()
    so = client.post("/api/v1/sales/orders", headers=admin_headers,
                     json={"customer_id": c["id"]}).get_json()
    order_id = so["id"]

    client.post(f"/api/v1/sales/orders/{order_id}/validate", headers=commercial_headers)
    client.post(f"/api/v1/sales/orders/{order_id}/cancel", headers=admin_headers)

    logs = _audit(client, admin_headers, "sales-orders", order_id)
    actions = [log["action"] for log in logs]
    assert "create" in actions
    assert "status_change" in actions


def test_delivery_operations_are_audited(client, admin_headers):
    c = client.post("/api/v1/sales/customers", headers=admin_headers,
                    json={"code": "AUD-C4", "name": "Client"}).get_json()
    d = client.post("/api/v1/sales/deliveries", headers=admin_headers,
                    json={"customer_id": c["id"]}).get_json()
    delivery_id = d["id"]

    client.post(f"/api/v1/sales/deliveries/{delivery_id}/cancel", headers=admin_headers)

    logs = _audit(client, admin_headers, "deliveries", delivery_id)
    actions = [log["action"] for log in logs]
    assert "create" in actions
    assert "status_change" in actions
