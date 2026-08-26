"""Audit des opérations de facturation (factures, paiements, avoirs)."""
import pytest
from datetime import date

from app.extensions import db
from app.models.accounting import AccountingPeriod, FiscalYear, Journal, JournalType


@pytest.fixture
def admin_headers(client):
    # Admin : création facture/paiement/avoir + lecture audit, mais PAS
    # invoice.issue (ségrégation des tâches, §7/§23 — M4).
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


@pytest.fixture
def comptable_headers(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "comptable", "password": "Comptable@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _open_period(app):
    """Ouvre une période comptable (requise pour enregistrer un règlement)."""
    with app.app_context():
        fy = FiscalYear(code="FYBILL", name="2026", start_date=date(2026, 1, 1),
                        end_date=date(2026, 12, 31), status="ouverte", is_closed=False)
        db.session.add(fy)
        db.session.commit()
        period = AccountingPeriod(
            fiscal_year_id=fy.id, code="PBILL", name="Période", number=1,
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            status="ouverte", is_closed=False,
        )
        db.session.add(period)
        db.session.commit()
        journal = Journal(code="BANK", name="Banque", journal_type=JournalType.BANK, is_active=True)
        db.session.add(journal)
        db.session.commit()


def _make_customer(client, headers, code):
    resp = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": code, "name": "Client"})
    assert resp.status_code == 201
    return resp.get_json()



def _audit(client, headers, module, entity_id=None):
    url = f"/api/v1/audit?module={module}"
    if entity_id:
        url += f"&entity_id={entity_id}"
    resp = client.get(url, headers=headers)
    assert resp.status_code == 200
    return resp.get_json()["items"]


def test_invoice_create_issue_cancel_are_audited(client, admin_headers, comptable_headers):
    customer = _make_customer(client, admin_headers, "AUB-1")
    inv = client.post("/api/v1/billing/invoices", headers=admin_headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "items": [{"description": "Produit", "quantity": 1, "unit_price": 100}],
    }).get_json()
    invoice_id = inv["id"]

    client.post(f"/api/v1/billing/invoices/{invoice_id}/issue", headers=comptable_headers)
    client.post(f"/api/v1/billing/invoices/{invoice_id}/cancel", headers=admin_headers)

    logs = _audit(client, admin_headers, "invoices", invoice_id)
    actions = [log["action"] for log in logs]
    assert "create" in actions
    assert "status_change" in actions


def test_payment_is_audited(client, admin_headers, app):
    _open_period(app)
    customer = _make_customer(client, admin_headers, "AUB-2")
    inv = client.post("/api/v1/billing/invoices", headers=admin_headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "items": [{"description": "Produit", "quantity": 2, "unit_price": 500}],
    }).get_json()
    pm = client.post("/api/v1/billing/methods", headers=admin_headers,
                     json={"code": "AUB-ESP", "label": "Espèces"}).get_json()

    resp = client.post(f"/api/v1/billing/invoices/{inv['id']}/pay", headers=admin_headers,
                       json={"payment_method_id": pm["id"], "amount": 500})
    assert resp.status_code == 200, resp.get_json()

    logs = _audit(client, admin_headers, "payments")
    assert any(log["action"] == "create" for log in logs)


def test_credit_note_is_audited(client, admin_headers):
    customer = _make_customer(client, admin_headers, "AUB-3")
    inv = client.post("/api/v1/billing/invoices", headers=admin_headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "items": [{"description": "Produit", "quantity": 1, "unit_price": 300}],
    }).get_json()

    resp = client.post("/api/v1/billing/credit-notes", headers=admin_headers,
                       json={"invoice_id": inv["id"], "amount": 100})
    assert resp.status_code == 201, resp.get_json()

    logs = _audit(client, admin_headers, "credit-notes")
    assert any(log["action"] == "create" for log in logs)