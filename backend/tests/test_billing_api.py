def _auth(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _make_customer(client, headers, code):
    r = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": code, "name": f"Client {code}"})
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def test_invoice_create_with_auto_reference(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B001")
    resp = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Pain classique", "quantity": 10, "unit_price": 300}],
    })
    assert resp.status_code == 201, resp.get_json()
    body = resp.get_json()
    assert body["reference"].startswith("FAC-")
    assert body["total_amount"] == 3600.0  # (10*300) * 1.2


def test_credit_note_auto_reference(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B002")
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Produit", "quantity": 1, "unit_price": 1000}],
    }).get_json()
    cn = client.post("/api/v1/billing/credit-notes", headers=headers,
                     json={"invoice_id": inv["id"], "amount": 500, "reason": "Retour"})
    assert cn.status_code == 201, cn.get_json()
    assert cn.get_json()["reference"].startswith("AVO-")


def test_record_payment_updates_status(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B003")
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Produit", "quantity": 2, "unit_price": 500}],
    }).get_json()
    pm = client.post("/api/v1/billing/methods", headers=headers,
                     json={"code": "ESP2", "label": "Espèces"}).get_json()
    resp = client.post(f"/api/v1/billing/invoices/{inv['id']}/pay", headers=headers,
                       json={"payment_method_id": pm["id"], "amount": 1200})
    assert resp.status_code == 200, resp.get_json()
    final = client.get(f"/api/v1/billing/invoices/{inv['id']}", headers=headers).get_json()
    assert final["status"] == "payee"


def test_invoice_status_not_settable_via_put(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B004")
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "items": [{"description": "Produit", "quantity": 1, "unit_price": 100}],
    }).get_json()
    resp = client.put(f"/api/v1/billing/invoices/{inv['id']}", headers=headers,
                      json={"status": "payee"})
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "STATUS_NOT_DIRECTLY_SETTABLE"


def test_invoice_not_editable_after_issue(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B005")
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "items": [{"description": "Produit", "quantity": 1, "unit_price": 100}],
    }).get_json()
    client.post(f"/api/v1/billing/invoices/{inv['id']}/issue", headers=headers)
    resp = client.put(f"/api/v1/billing/invoices/{inv['id']}", headers=headers,
                      json={"notes": "modif"})
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "INVOICE_NOT_EDITABLE"


def test_invoice_creation_is_atomic(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B006")
    resp = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "items": [
            {"description": "Produit OK", "quantity": 1, "unit_price": 100},
            {"description": "Quantité négative", "quantity": -1, "unit_price": 10},
        ],
    })
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "INVOICE_LINE_NEGATIVE_QUANTITY"

    listed = client.get("/api/v1/billing/invoices", headers=headers).get_json()
    assert listed["total"] == 0