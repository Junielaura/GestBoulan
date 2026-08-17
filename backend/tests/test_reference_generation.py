from app.models.billing import Invoice, InvoiceStatus, InvoiceType, PaymentMethod
from app.models.sales import Customer, CustomerType, CustomerStatus, SalesOrder
from app.extensions import db


def _make_customer():
    c = Customer(
        code="C0001", name="Client Test",
        customer_type=CustomerType.PARTICULIER, status=CustomerStatus.ACTIF,
    )
    db.session.add(c)
    db.session.flush()
    return c


def _make_payment_method():
    pm = PaymentMethod(code="ESP", label="Espèces", is_active=True)
    db.session.add(pm)
    db.session.flush()
    return pm


def test_generate_reference_sequential(app):
    with app.app_context():
        c = _make_customer()
        pm = _make_payment_method()
        db.session.commit()

        inv1 = Invoice(invoice_type=InvoiceType.CLIENT, customer_id=c.id, status=InvoiceStatus.DRAFT, reference="")
        db.session.add(inv1)
        db.session.commit()
        assert inv1.reference == ""  # à générer explicitement

        # Génération via le service : deux factures distinctes
        from app.services import reference_service
        inv1.reference = reference_service.generate_reference("FAC")
        db.session.commit()
        inv2 = Invoice(invoice_type=InvoiceType.CLIENT, customer_id=c.id, status=InvoiceStatus.DRAFT, reference="")
        db.session.add(inv2)
        db.session.commit()
        inv2.reference = reference_service.generate_reference("FAC")
        db.session.commit()

        assert inv1.reference.startswith("FAC-")
        assert inv1.reference != inv2.reference
        assert inv1.reference.endswith("0001")


def test_sales_order_auto_reference(app):
    with app.app_context():
        c = _make_customer()
        db.session.commit()
        from app.services import sales_service
        so = sales_service.create_sales_order({"customer_id": c.id, "status": "draft"})
        assert so.reference.startswith("SO-")


def test_delivery_auto_reference(app):
    with app.app_context():
        c = _make_customer()
        db.session.commit()
        from app.services import sales_service
        d = sales_service.create_delivery({"customer_id": c.id, "status": "scheduled"})
        assert d.reference.startswith("LIV-")