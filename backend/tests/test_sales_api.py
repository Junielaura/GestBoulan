def _auth(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert r.status_code == 200
    token = r.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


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