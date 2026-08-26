from datetime import datetime, timezone
from decimal import Decimal

from app.extensions import db
from app.models.accounting import TaxRate, Tax
from app.models.billing import InvoiceType, InvoiceStatus


def _auth(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _make_customer(client, headers, code):
    r = client.post("/api/v1/sales/customers", headers=headers, json={"code": code, "name": f"Client {code}"})
    return r.get_json()


def test_default_tax_is_twenty_percent(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "TX01")
    resp = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Pain", "quantity": 10, "unit_price": 300}],
    })
    assert resp.status_code == 201, resp.get_json()
    assert resp.get_json()["total_amount"] == 3600.0  # 3000 * 1.2


def test_configured_tax_rate_is_applied(app, client):
    headers = _auth(client)
    with app.app_context():
        rate = TaxRate(name="TVA 10%", rate=Decimal("0.10"), tax_type=Tax("TVA 10%"),
                       is_active=True, valid_from=datetime(2020, 1, 1, tzinfo=timezone.utc))
        db.session.add(rate)
        db.session.commit()
    customer = _make_customer(client, headers, "TX02")
    resp = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Pain", "quantity": 10, "unit_price": 300}],
    })
    assert resp.status_code == 201, resp.get_json()
    assert resp.get_json()["total_amount"] == 3300.0  # 3000 * 1.1
