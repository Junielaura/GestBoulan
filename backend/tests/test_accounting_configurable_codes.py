from datetime import date

from app.extensions import db
from app.models.accounting import (
    Account, AccountType, Journal, JournalType, AccountingPeriod, FiscalYear,
)
from app.models.billing import InvoiceType


def _auth(client):
    # Admin : création client/fournisseur/facture, mais PAS invoice.issue
    # (ségrégation des tâches, §7/§23 — M4).
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _auth_comptable(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "comptable", "password": "Comptable@123456"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _open_period(app):
    with app.app_context():
        fy = FiscalYear(code="FYC", name="2026", start_date=date(2026, 1, 1),
                        end_date=date(2026, 12, 31), status="ouverte", is_closed=False)
        db.session.add(fy)
        db.session.commit()
        period = AccountingPeriod(
            fiscal_year_id=fy.id, code="PC", name="Période", number=1,
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            status="ouverte", is_closed=False,
        )
        db.session.add(period)
        db.session.commit()
        return period.id


def test_sales_revenue_account_code_is_configurable(app, client):
    headers = _auth(client)
    comptable = _auth_comptable(client)
    app.config["ACCOUNTING_SALES_CODE"] = "707"
    _open_period(app)
    with app.app_context():
        db.session.add(Journal(code="VTE", name="Ventes", journal_type=JournalType.SALES, is_active=True))
        db.session.commit()
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "CFG1", "name": "Client Config"}).get_json()
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client", "customer_id": cust["id"], "status": "brouillon",
        "items": [{"description": "Pain", "quantity": 2, "unit_price": 100}],
    }).get_json()
    assert client.post(f"/api/v1/billing/invoices/{inv['id']}/issue", headers=comptable).status_code == 200

    with app.app_context():
        acc = Account.query.filter_by(code="707", account_type=AccountType.REVENUE).first()
        assert acc is not None, "Le compte de produit doit utiliser le code configuré (707)"


def test_purchase_account_code_is_configurable(app, client):
    headers = _auth(client)
    comptable = _auth_comptable(client)
    app.config["ACCOUNTING_PURCHASE_CODE"] = "607"
    period_id = _open_period(app)
    with app.app_context():
        db.session.add(Journal(code="ACH", name="Achats", journal_type=JournalType.PURCHASE, is_active=True))
        db.session.commit()
    sup = client.post("/api/v1/suppliers", headers=headers,
                      json={"code": "CFGSUP", "name": "Fournisseur Config"}).get_json()
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "fournisseur", "supplier_id": sup["id"], "status": "brouillon",
        "items": [{"description": "Farine", "quantity": 2, "unit_price": 100}],
    }).get_json()
    assert client.post(f"/api/v1/billing/invoices/{inv['id']}/issue", headers=comptable).status_code == 200

    with app.app_context():
        acc = Account.query.filter_by(code="607", account_type=AccountType.EXPENSE).first()
        assert acc is not None, "Le compte d'achat doit utiliser le code configuré (607)"
