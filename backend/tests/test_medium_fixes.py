from datetime import date

from app.extensions import db
from app.models.accounting import (
    Account, AccountType, Journal, JournalType, AccountingPeriod, FiscalYear, CustomerAccount,
)


def _auth(client):
    # Commercial : création client/commande/livraison du cycle de vie ventes.
    # L'admin ne peut pas émettre de facture (invoice.issue, M4 — §7/§23).
    r = client.post("/api/v1/auth/login", json={"identifier": "commercial", "password": "Commercial@123456"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _auth_comptable(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "comptable", "password": "Comptable@123456"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _setup_accounting_no_customer_account(app, customer_id):
    with app.app_context():
        fy = FiscalYear(code="FY2026", name="2026", start_date=date(2026, 1, 1),
                        end_date=date(2026, 12, 31), status="ouverte", is_closed=False)
        db.session.add(fy)
        db.session.commit()
        period = AccountingPeriod(
            fiscal_year_id=fy.id, code="P1", name="Période 1", number=1,
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            status="ouverte", is_closed=False,
        )
        db.session.add(period)
        journal = Journal(code="VTE", name="Ventes", journal_type=JournalType.SALES, is_active=True)
        db.session.add(journal)
        revenue = Account(code="700", name="Ventes", account_type=AccountType.REVENUE, is_active=True)
        db.session.add(revenue)
        db.session.commit()
        return {"period_id": period.id, "journal_id": journal.id, "revenue_id": revenue.id}


def test_issue_invoice_auto_creates_customer_account(app, client):
    headers = _auth(client)  # commercial : création client
    comptable = _auth_comptable(client)  # comptable : création + émission facture
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "AUTOC", "name": "Client Auto"}).get_json()
    ids = _setup_accounting_no_customer_account(app, cust["id"])
    inv = client.post("/api/v1/billing/invoices", headers=comptable, json={
        "invoice_type": "client", "customer_id": cust["id"], "status": "brouillon",
        "items": [{"description": "Pain", "quantity": 10, "unit_price": 300}],
    }).get_json()
    # Aucun CustomerAccount pré-configuré : l'écriture doit malgré tout être générée.
    assert client.post(f"/api/v1/billing/invoices/{inv['id']}/issue", headers=comptable).status_code == 200

    from app.models.accounting import JournalEntry, JournalEntryLine
    with app.app_context():
        assert CustomerAccount.query.filter_by(customer_id=cust["id"]).first() is not None
        entry = JournalEntry.query.filter_by(journal_id=ids["journal_id"]).first()
        assert entry is not None
        assert entry.status.value == "postee"
        lines = JournalEntryLine.query.filter_by(entry_id=entry.id).all()
        assert any(l.account_id == ids["revenue_id"] and l.credit for l in lines)


def test_sales_order_rejects_negative_quantity(client):
    headers = _auth(client)
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "NEG1", "name": "Client"}).get_json()
    resp = client.post("/api/v1/sales/orders", headers=headers, json={
        "customer_id": cust["id"],
        "items": [{"product_id": 999999, "quantity": -3, "unit_price": 10}],
    })
    assert resp.status_code == 422


def test_delivery_rejects_negative_quantity(client):
    headers = _auth(client)
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "NEG2", "name": "Client"}).get_json()
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": cust["id"]}).get_json()
    resp = client.post("/api/v1/sales/deliveries", headers=headers, json={
        "customer_id": cust["id"], "sales_order_id": so["id"],
        "items": [{"sales_order_item_id": 1, "quantity": -1}],
    })
    assert resp.status_code == 422
