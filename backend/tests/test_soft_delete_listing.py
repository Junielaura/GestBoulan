from app.extensions import db
from app.models.sales import Customer, SalesOrder, SalesOrderStatus
from app.models.purchasing import Supplier


def _auth(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def test_soft_deleted_customer_excluded_from_list(app, client):
    headers = _auth(client)
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "SDC1", "name": "Client SD"}).get_json()
    with app.app_context():
        c = db.session.get(Customer, cust["id"])
        c.is_active = False
        db.session.commit()
    listed = client.get("/api/v1/sales/customers", headers=headers).get_json()
    assert all(i["id"] != cust["id"] for i in listed["items"])


def test_soft_deleted_supplier_excluded_from_default_list(app, client):
    headers = _auth(client)
    sup = client.post("/api/v1/suppliers", headers=headers,
                      json={"code": "SDS1", "name": "Fournisseur SD"}).get_json()
    with app.app_context():
        s = db.session.get(Supplier, sup["id"])
        s.is_active = False
        db.session.commit()
    listed = client.get("/api/v1/suppliers", headers=headers).get_json()
    assert all(i["id"] != sup["id"] for i in listed["items"])
    # mais recoverable via le filtre actif=false
    listed_inactive = client.get("/api/v1/suppliers?is_active=false", headers=headers).get_json()
    assert any(i["id"] == sup["id"] for i in listed_inactive["items"])


def test_soft_deleted_sales_order_excluded_from_list(app, client):
    headers = _auth(client)
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "SDO1", "name": "Client SD"}).get_json()
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": cust["id"]}).get_json()
    with app.app_context():
        o = db.session.get(SalesOrder, so["id"])
        o.is_active = False
        db.session.commit()
    listed = client.get("/api/v1/sales/orders", headers=headers).get_json()
    assert all(i["id"] != so["id"] for i in listed["items"])
