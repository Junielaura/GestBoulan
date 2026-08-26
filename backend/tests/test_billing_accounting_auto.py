"""Tests ciblés M6 (facture auto à la livraison) et M7 (écriture comptable obligatoire).

Les tests exercent les *services* directement (sans passer par la couche HTTP /
permissions de routes) afin de valider la logique métier M6/M7 de façon
déterministe, indépendamment des restrictions de rôles (M4 en cours dans le repo).
"""
from datetime import date
from decimal import Decimal

from app.extensions import db
from app.models.accounting import (
    Account, AccountType, Journal, JournalType, AccountingPeriod,
    FiscalYear, CustomerAccount, JournalEntry, JournalEntryLine,
)
from app.models.billing import Invoice, InvoiceStatus, InvoiceType, PaymentMethod
from app.models.reference import Product, Unit
from app.models.stock import (
    StockBatch, StockLocation, StockMovement, StockMovementDirection, StockMovementType,
)
from app.models.audit import AuditLog
from app.services import sales_service, billing_service


# -- Helpers --

def _make_customer():
    return sales_service.create_customer({
        "code": "CUST-M67", "name": "Client M6/M7",
        "customer_type": "particulier", "status": "actif",
    })


def _setup_accounting(customer_id):
    """Paramètre la comptabilité (journal de ventes + période ouverte + comptes)."""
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
    sales_journal = Journal(code="VTE", name="Ventes", journal_type=JournalType.SALES, is_active=True)
    db.session.add(sales_journal)
    bank_journal = Journal(code="BQ", name="Banque", journal_type=JournalType.BANK, is_active=True)
    db.session.add(bank_journal)
    # Compte banque (512) créé AVANT le compte client (411) pour que la
    # résolution de l'écriture de règlement choisisse bien 512.
    bank_acc = Account(code="512", name="Banque", account_type=AccountType.ASSET, is_active=True)
    db.session.add(bank_acc)
    revenue = Account(code="701", name="Ventes", account_type=AccountType.REVENUE, is_active=True)
    db.session.add(revenue)
    cust_acc = Account(code="411-CUST", name="Client M6/M7",
                       account_type=AccountType.ASSET, is_active=True)
    db.session.add(cust_acc)
    db.session.commit()
    ca = CustomerAccount(customer_id=customer_id, account_id=cust_acc.id, is_primary=True)
    db.session.add(ca)
    db.session.commit()
    return {
        "period_id": period.id, "sales_journal_id": sales_journal.id,
        "bank_journal_id": bank_journal.id, "bank_account_id": bank_acc.id,
        "revenue_id": revenue.id, "customer_account_id": cust_acc.id,
    }


def _create_invoice(customer_id, amount=300, qty=10):
    return billing_service.create_invoice({
        "invoice_type": InvoiceType.CLIENT.value,
        "customer_id": customer_id,
        "status": InvoiceStatus.DRAFT.value,
        "items": [{"description": "Pain", "quantity": qty, "unit_price": amount}],
    })


# -- M7 : écriture comptable obligatoire (créance 411 / 701) à l'émission --

def test_issue_invoice_creates_receivable_411_701(app):
    with app.app_context():
        customer = _make_customer()
        ids = _setup_accounting(customer.id)
        inv = _create_invoice(customer.id)

        billing_service.issue_invoice(inv.id)

        entry = JournalEntry.query.filter_by(journal_id=ids["sales_journal_id"]).first()
        assert entry is not None
        assert entry.status.value == "postee"
        lines = JournalEntryLine.query.filter_by(entry_id=entry.id).all()
        debit_411 = [l for l in lines
                     if l.account_id == ids["customer_account_id"] and float(l.debit or 0) > 0]
        credit_701 = [l for l in lines
                      if l.account_id == ids["revenue_id"] and float(l.credit or 0) > 0]
        assert len(debit_411) == 1
        assert len(credit_701) == 1
        assert float(debit_411[0].debit) == 3600.0
        assert float(credit_701[0].credit) == 3600.0


def test_issue_invoice_fails_without_accounting(app):
    from app.errors.exceptions import ValidationError

    with app.app_context():
        customer = _make_customer()
        inv = _create_invoice(customer.id)

        raised = None
        try:
            billing_service.issue_invoice(inv.id)
        except ValidationError as e:
            raised = e

        assert raised is not None, "L'émission sans compta doit échouer"
        assert raised.code == "ACCOUNTING_NOT_CONFIGURED"

        refreshed = db.session.get(Invoice, inv.id)
        assert refreshed.status.value == "brouillon"
        assert JournalEntry.query.count() == 0


def test_record_payment_creates_settlement_entry(app):
    with app.app_context():
        customer = _make_customer()
        ids = _setup_accounting(customer.id)
        inv = _create_invoice(customer.id)
        billing_service.issue_invoice(inv.id)

        pm = PaymentMethod(code="VIREM", label="Virement", is_active=True)
        db.session.add(pm)
        db.session.commit()

        billing_service.record_payment(inv.id, {"payment_method_id": pm.id, "amount": 3600.0})

        inv_db = db.session.get(Invoice, inv.id)
        assert inv_db.status.value == "payee"
        # Au moins 2 écritures : créance (émission) + règlement.
        assert JournalEntry.query.count() >= 2
        bank_lines = JournalEntryLine.query.filter_by(account_id=ids["bank_account_id"]).all()
        assert len(bank_lines) >= 1
        assert float(bank_lines[0].debit) == 3600.0


# -- M6 : facture brouillon générée automatiquement à la livraison --

def _build_delivery_env():
    unit = Unit.query.first()
    loc = StockLocation.query.first()
    product = Product(
        reference="PTESTM6", label="Produit M6", unit_id=unit.id,
        sale_price=Decimal("10"), stock_min=0, stock_alert=0,
        is_finished=True, is_active=True,
    )
    db.session.add(product)
    db.session.commit()
    batch = StockBatch(
        reference="LTESTM6", product_id=product.id, location_id=loc.id,
        is_active=True, blocked=False,
    )
    db.session.add(batch)
    db.session.commit()
    db.session.add(StockMovement(
        batch_id=batch.id, direction=StockMovementDirection.IN,
        movement_type=StockMovementType.PRODUCTION_OUTPUT, quantity=Decimal("50"),
    ))
    db.session.commit()

    customer = _make_customer()
    so = sales_service.create_sales_order({
        "customer_id": customer.id,
        "items": [{"product_id": product.id, "quantity": 5, "unit_price": 10}],
    })
    return customer, so


def test_ship_delivery_creates_draft_invoice_linked(app):
    with app.app_context():
        customer, so = _build_delivery_env()

        sales_service.validate_sales_order(so.id)
        sales_service.reserve_sales_order(so.id)
        sales_service.prepare_sales_order(so.id)
        sales_service.mark_ready_sales_order(so.id)
        sales_service.ship_sales_order(so.id)

        so_item_id = so.items[0].id
        delivery = sales_service.create_delivery({
            "customer_id": customer.id,
            "sales_order_id": so.id,
            "items": [{"sales_order_item_id": so_item_id, "quantity": 5}],
        })
        sales_service.prepare_delivery(delivery.id)
        sales_service.ship_delivery(delivery.id)

        log = (
            AuditLog.query
            .filter(AuditLog.action == "create_from_delivery")
            .filter(AuditLog.entity == "Invoice")
            .filter(AuditLog.new_values["delivery_id"].astext == str(delivery.id))
            .first()
        )
        assert log is not None, "Aucune facture générée/liaison tracée pour la livraison"
        inv = db.session.get(Invoice, int(log.new_values["invoice_id"]))
        assert inv is not None
        assert inv.status.value == "brouillon"
        assert inv.invoice_type.value == "client"
        assert inv.customer_id == customer.id
        # Idempotence : une seule facture pour le client (la livraison n'est expédiée qu'une fois).
        invoices = Invoice.query.filter_by(customer_id=customer.id).all()
        assert len(invoices) == 1
