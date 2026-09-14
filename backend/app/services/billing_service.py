from sqlalchemy import func
from datetime import datetime, timezone
from decimal import Decimal
from flask import current_app

from app.errors.exceptions import (
    ConflictError, NotFoundError, ValidationError,
)
from app.extensions import db
from app.models.billing import (
    Invoice, InvoiceStatus, InvoiceType, PaymentMethod, Payment,
    CreditNote, InvoiceItem,
)
from app.models.reference import Product, Unit
from app.models.sales import SalesOrder, Delivery, Customer, SalesOrderStatus, DeliveryStatus
from app.models.purchasing import Supplier
from app.services import reference_service
from app.utils.audit import audit


def _resolve_tax_rate():
    """Résout le taux de TVA applicable depuis la configuration (TaxRate actif).

    Ordre de résolution : (1) TaxRate actif et valide à la date du jour,
    (2) DEFAULT_TAX_RATE de la configuration Flask, (3) 20% par défaut.
    """
    from datetime import datetime as _dt
    from app.models.accounting import TaxRate
    now = _dt.now(timezone.utc)
    active = (
        TaxRate.query
        .filter(
            TaxRate.is_active.is_(True),
            TaxRate.valid_from <= now,
            db.or_(TaxRate.valid_to.is_(None), TaxRate.valid_to >= now),
        )
        .order_by(TaxRate.valid_from.desc())
        .first()
    )
    if active is not None:
        return Decimal(str(active.rate))
    default = None
    try:
        default = current_app.config.get("DEFAULT_TAX_RATE")
    except Exception:
        default = None
    if default is None:
        return Decimal("0.20")
    return Decimal(str(default))


# -- Invoice Service --
def list_invoices(page=1, limit=20, search=None, invoice_type=None, status=None):
    from app.models.billing import Invoice
    q = Invoice.query
    if search:
        q = q.filter(Invoice.reference.ilike(f"%{search}%"))
    if invoice_type:
        try:
            inv_type = InvoiceType(invoice_type)
        except ValueError:
            raise ValidationError("Type de facture invalide.", code="INVALID_INVOICE_TYPE")
        q = q.filter(Invoice.invoice_type == inv_type)
    if status:
        try:
            status_enum = InvoiceStatus(status)
        except ValueError:
            raise ValidationError("Statut invalide.", code="INVALID_STATUS")
        q = q.filter(Invoice.status == status_enum)
    total = q.count()
    items = [
        i.to_dict() for i in
        q.order_by(Invoice.issue_date.desc())
        .limit(limit).offset((page - 1) * limit).all()
    ]
    return {"items": items, "total": total, "page": page, "limit": limit}


def get_invoice(invoice_id):
    from app.models.billing import Invoice
    i = db.session.get(Invoice, invoice_id)
    if not i:
        raise NotFoundError("Facture introuvable.", code="INVOICE_NOT_FOUND")
    return i


def create_invoice(data):
    from app.models.billing import Invoice, InvoiceStatus, InvoiceType

    invoice_type = data.get("invoice_type")
    if invoice_type == InvoiceType.CLIENT.value:
        customer_id = data.get("customer_id")
        if not customer_id:
            raise ValidationError("Customer ID requis pour une facture client.", code="VALIDATION_ERROR")
        customer = db.session.get(Customer, customer_id)
        if not customer:
            raise NotFoundError("Client introuvable.", code="CUSTOMER_NOT_FOUND")
        supplier_id = None
    else:
        supplier_id = data.get("supplier_id")
        customer_id = None

    reference = data.get("reference")
    if not reference:
        reference = reference_service.generate_reference("FAC")

    try:
        status = InvoiceStatus(data.get("status", "brouillon"))
    except ValueError:
        status = InvoiceStatus.DRAFT

    invoice = Invoice(
        reference=reference,
        invoice_type=invoice_type,
        customer_id=customer_id,
        supplier_id=supplier_id,
        status=status,
        issue_date=data.get("issue_date"),
        due_date=data.get("due_date"),
        discount_amount=data.get("discount_amount", 0),
        notes=data.get("notes"),
    )

    db.session.add(invoice)
    db.session.flush()
    inv_type = invoice.invoice_type.value if hasattr(invoice.invoice_type, "value") else invoice.invoice_type
    inv_status = invoice.status.value if hasattr(invoice.status, "value") else invoice.status
    audit("create", "invoices", "Invoice", invoice.id, new_values={
        "reference": invoice.reference, "invoice_type": inv_type,
        "status": inv_status,
    })

    # Handle items if provided
    items_data = data.get("items") or []
    for item_data in items_data:
        description = item_data.get("description", "")
        quantity = item_data.get("quantity", 0)
        if quantity < 0:
            raise ValidationError(
                "La quantité d'une ligne de facture ne peut pas être négative.",
                code="INVOICE_LINE_NEGATIVE_QUANTITY",
            )
        unit_price = item_data.get("unit_price", 0)
        discount_percent = item_data.get("discount_percent", 0)
        unit_total = quantity * unit_price

        item = InvoiceItem(
            description=description,
            quantity=quantity,
            unit_price=unit_price,
            discount_percent=discount_percent,
            unit_total=unit_total,
        )
        invoice.items.append(item)

    # Recompute totals
    invoice.subtotal = sum(item.unit_total for item in invoice.items)
    invoice.tax_amount = float(invoice.subtotal) * float(_resolve_tax_rate())
    invoice.total_amount = invoice.subtotal + invoice.tax_amount - invoice.discount_amount

    db.session.add(invoice)
    db.session.commit()
    return invoice


def update_invoice(invoice_id, data):
    from app.models.billing import Invoice
    invoice = get_invoice(invoice_id)
    if invoice.status != InvoiceStatus.DRAFT:
        raise ConflictError(
            "Facture modifiable uniquement à l'état brouillon.",
            code="INVOICE_NOT_EDITABLE",
        )
    if "status" in data:
        raise ValidationError(
            "Le statut d'une facture se modifie via ses transitions dédiées.",
            code="STATUS_NOT_DIRECTLY_SETTABLE",
        )
    for field in ("discount_amount", "notes"):
        if field in data:
            setattr(invoice, field, data[field])
    # Recompute totals
    invoice.subtotal = sum(item.unit_total for item in invoice.items)
    invoice.tax_amount = float(invoice.subtotal) * float(_resolve_tax_rate())
    invoice.total_amount = invoice.subtotal + invoice.tax_amount - invoice.discount_amount
    db.session.add(invoice)
    audit("update", "invoices", "Invoice", invoice.id, new_values=data)
    db.session.commit()
    return invoice


def issue_invoice(invoice_id):
    from app.models.billing import InvoiceStatus
    from app.services.accounting_service import AccountingService

    invoice = get_invoice(invoice_id)
    if invoice.status != InvoiceStatus.DRAFT:
        raise ValidationError("Seule une facture en brouillon peut etre emissee.", code="INVOICE_NOT_DRAFT")

    # Pré-émission : on passe la facture en ISSUED (flush, pas de commit) afin de
    # pouvoir générer l'écriture comptable (créance) obligatoire dans la foulée,
    # dans la même transaction logique que l'émission du document.
    old_status = invoice.status.value
    invoice.status = InvoiceStatus.ISSUED
    invoice.issue_date = datetime.now(timezone.utc)
    db.session.add(invoice)
    db.session.flush()

    # L'écriture comptable (créance 411 / 701) est OBLIGATOIRE : si la
    # comptabilité n'est pas paramétrée (journal de ventes, période ouverte,
    # comptes requis), on échoue proprement — la facture reste en brouillon et
    # aucune créance orpheline n'est émise.
    result = AccountingService.generate_entry_from_invoice(invoice.id)
    if isinstance(result, tuple) and result[1] != 201:
        reason = result[0].get("error") if isinstance(result[0], dict) else str(result[0])
        db.session.rollback()
        raise ValidationError(
            f"Comptabilité non configurée : émission de la facture impossible ({reason}).",
            code="ACCOUNTING_NOT_CONFIGURED",
        )

    audit("status_change", "invoices", "Invoice", invoice.id,
          old_values={"status": old_status}, new_values={"status": "emise"})
    db.session.commit()
    return invoice


def cancel_invoice(invoice_id):
    from app.models.billing import InvoiceStatus
    invoice = get_invoice(invoice_id)
    if invoice.status in (InvoiceStatus.PAID, InvoiceStatus.ISSUED):
        raise ValidationError("Impossible d'annuler une facture deja emissee ou payee.", code="INVOICE_ALREADY_ISSUED")
    old_status = invoice.status.value
    invoice.status = InvoiceStatus.CANCELLED
    invoice.cancelled_at = datetime.now(timezone.utc)
    db.session.add(invoice)
    audit("status_change", "invoices", "Invoice", invoice.id,
          old_values={"status": old_status}, new_values={"status": "annulee"})
    db.session.commit()
    return invoice


def record_payment(invoice_id, data):
    from app.models.billing import Invoice, Payment, PaymentMethod
    from app.errors.exceptions import ValidationError
    
    invoice = get_invoice(invoice_id)
    payment_method_id = data.get("payment_method_id")
    amount = data.get("amount")

    if not payment_method_id:
        raise ValidationError("Identifiant de methode de paiement requis.", code="VALIDATION_ERROR")
    if not amount or amount <= 0:
        raise ValidationError("Montant de paiement requis et superieur a zero.", code="VALIDATION_ERROR")

    payment_method = db.session.get(PaymentMethod, payment_method_id)
    if not payment_method:
        raise NotFoundError("Methode de paiement introuvable.", code="PAYMENT_METHOD_NOT_FOUND")

    # Check if a payment with the same idempotency key already exists
    idempotency_key = data.get("idempotency_key")
    if idempotency_key:
        existing_payment = Payment.query.filter(
            Payment.idempotency_key == idempotency_key,
            Payment.invoice_id == invoice.id
        ).first()
        if existing_payment:
            return existing_payment

    # Check if amount exceeds remaining due
    total_paid = sum(p.amount for p in invoice.payments)
    amount_due = invoice.total_amount - total_paid
    if amount > amount_due:
        raise ValidationError(
            f"Le montant depasse le due restant de {amount_due}.",
            code="PAYMENT_EXCEEDS_DUE",
        )

    # Create payment
    from app.services import reference_service
    reference = data.get("reference") or reference_service.generate_reference("PAI")
    lettrage_ref = invoice.reference  # Lettrage: lier le paiement à la facture
    payment = Payment(
        reference=reference,
        invoice_id=invoice.id,
        payment_method_id=payment_method_id,
        amount=amount,
        payment_date=datetime.now(timezone.utc),
        transaction_id=data.get("transaction_id"),
        notes=data.get("notes"),
        lettrage_reference=lettrage_ref,
    )
    db.session.add(payment)
    db.session.flush()
    audit("create", "payments", "Payment", payment.id, new_values={
        "reference": payment.reference, "invoice_id": payment.invoice_id,
        "amount": float(payment.amount), "lettrage_reference": lettrage_ref,
    })

    # Mise à jour du statut de la facture (flush, pas de commit).
    total_paid_after = total_paid + amount
    if total_paid_after >= invoice.total_amount and invoice.status != InvoiceStatus.PAID:
        invoice.status = InvoiceStatus.PAID
        invoice.payment_date = datetime.now(timezone.utc)
    elif total_paid_after > 0 and invoice.status != InvoiceStatus.PARTIALLY_PAID:
        invoice.status = InvoiceStatus.PARTIALLY_PAID

    db.session.add(invoice)
    db.session.flush()

    # L'écriture de règlement est OBLIGATOIRE : si la comptabilité n'est pas
    # paramétrée, on échoue proprement — le paiement et le changement de statut
    # de la facture sont annulés (aucune écriture orpheline).
    from app.services.accounting_service import AccountingService
    result = AccountingService.generate_entry_from_payment(payment.id)
    if isinstance(result, tuple) and result[1] != 201:
        reason = result[0].get("error") if isinstance(result[0], dict) else str(result[0])
        db.session.rollback()
        raise ValidationError(
            f"Comptabilité non configurée : règlement impossible ({reason}).",
            code="ACCOUNTING_NOT_CONFIGURED",
        )

    db.session.commit()
    return invoice


def create_credit_note(invoice_id, data):
    from app.models.billing import Invoice, CreditNote
    amount = data.get("amount")
    reason = data.get("reason", "Avoir sur facture")

    if not amount or amount <= 0:
        raise ValidationError("Montant de l'avoir requis et superieur a zero.", code="VALIDATION_ERROR")

    # Check if already used by a payment
    invoice_obj = db.session.get(Invoice, invoice_id)
    if not invoice_obj:
        raise NotFoundError("Facture introuvable.", code="INVOICE_NOT_FOUND")

    if amount > invoice_obj.total_amount:
        raise ValidationError("L'avoir ne peut pas depasser le montant total de la facture.", code="CREDIT_EXCEEDS_TOTAL")

    if invoice_obj.credit_note and invoice_obj.credit_note.used_by_payment_id:
        raise ValidationError("Cet avoir a deja ete utilise par un paiement.", code="CREDIT_ALREADY_USED")

    credit_note = CreditNote(
        reference="",  # Will be set by reference_service
        invoice_id=invoice_id,
        amount=amount,
        reason=reason,
    )
    # Generate reference
    from app.services import reference_service
    credit_note.reference = reference_service.generate_reference("AVO")
    db.session.add(credit_note)
    db.session.flush()
    audit("create", "credit-notes", "CreditNote", credit_note.id, new_values={
        "reference": credit_note.reference, "invoice_id": credit_note.invoice_id,
        "amount": float(credit_note.amount),
    })
    db.session.commit()
    return credit_note


# -- Delivery/Order to Invoice helpers --
def create_invoice_from_order(order_id):
    from app.services.sales_service import get_sales_order
    
    so = get_sales_order(order_id)
    if not so:
        from app.errors.exceptions import NotFoundError
        raise NotFoundError("Commande client introuvable.", code="SALES_ORDER_NOT_FOUND")
    
    if so.status != SalesOrderStatus.SHIPPED:
        from app.errors.exceptions import ValidationError
        raise ValidationError("La commande doit etre en statut SHIPPED.", code="ORDER_NOT_SHIPPED")
    
    customer = so.customer
    
    data = {
        "invoice_type": InvoiceType.CLIENT.value,
        "customer_id": customer.id,
        "reference": reference_service.generate_reference("FAC"),
        "status": InvoiceStatus.DRAFT.value,
        "items": [],
    }
    
    # Add order items
    for item in so.items:
        data["items"].append({
            "description": item.product.label if item.product else "Produit",
            "quantity": item.quantity,
            "unit_price": item.unit_price,
        })
    
    return create_invoice(data)


def create_invoice_from_delivery(delivery_id):
    from app.services.sales_service import get_delivery
    
    d = get_delivery(delivery_id)
    if not d:
        from app.errors.exceptions import NotFoundError
        raise NotFoundError("Livraison introuvable.", code="DELIVERY_NOT_FOUND")
    
    if d.status != DeliveryStatus.COMPLETED:
        from app.errors.exceptions import ValidationError
        raise ValidationError("La livraison doit etre terminee.", code="DELIVERY_NOT_COMPLETED")
    
    customer = d.customer
    
    data = {
        "invoice_type": InvoiceType.CLIENT.value,
        "customer_id": customer.id,
        "reference": reference_service.generate_reference("FAC"),
        "status": InvoiceStatus.DRAFT.value,
        "items": [],
    }
    
    # Add delivery items
    for item in d.items:
        product_label = "Produit"
        so_item = item.sales_order_item
        if so_item is not None and so_item.product is not None:
            product_label = so_item.product.label
        unit_price = float(so_item.unit_price) if so_item is not None else 0
        data["items"].append({
            "description": f"Livraison - {product_label}",
            "quantity": float(item.quantity),
            "unit_price": unit_price,
        })
    
    return create_invoice(data)


def create_supplier_invoice(supplier_id, data):
    supplier = db.session.get(Supplier, supplier_id)
    if not supplier:
        from app.errors.exceptions import NotFoundError
        raise NotFoundError("Fournisseur introuvable.", code="SUPPLIER_NOT_FOUND")
    
    data = {
        "invoice_type": InvoiceType.FOURNISSEUR.value,
        "supplier_id": supplier_id,
        "reference": reference_service.generate_reference("FACF"),
        "status": InvoiceStatus.DRAFT.value,
        "items": data.get("items", []),
    }
    
    return create_invoice(data)


def list_overdue(page=1, limit=20, invoice_type=None):
    from app.models.billing import InvoiceStatus
    now = datetime.now(timezone.utc)
    q = Invoice.query.filter(
        Invoice.status.in_([InvoiceStatus.ISSUED, InvoiceStatus.OVERDUE, InvoiceStatus.PARTIALLY_PAID]),
        Invoice.due_date.isnot(None),
        Invoice.due_date < now,
    )
    if invoice_type:
        try:
            inv_type = InvoiceType(invoice_type)
        except ValueError:
            raise ValidationError("Type de facture invalide.", code="INVALID_INVOICE_TYPE")
        q = q.filter(Invoice.invoice_type == inv_type)
    total = q.count()
    items = [
        i.to_dict() for i in
        q.order_by(Invoice.due_date.asc())
        .limit(limit).offset((page - 1) * limit).all()
    ]
    return {"items": items, "total": total, "page": page, "limit": limit}


def get_invoice_balance(invoice_id):
    invoice = get_invoice(invoice_id)
    total_paid = sum(float(p.amount or 0) for p in invoice.payments)
    total_amount = float(invoice.total_amount or 0)
    return {
        "invoice_id": invoice.id,
        "reference": invoice.reference,
        "total_amount": total_amount,
        "total_paid": total_paid,
        "balance_due": round(total_amount - total_paid, 2),
        "status": invoice.status.value,
    }


def list_payments(page=1, limit=20, invoice_id=None):
    """List payments, optionally filtered by invoice."""
    from app.models.billing import Payment
    q = Payment.query
    if invoice_id:
        q = q.filter(Payment.invoice_id == invoice_id)
    total = q.count()
    items = [
        p.to_dict() for p in
        q.order_by(Payment.payment_date.desc())
        .limit(limit).offset((page - 1) * limit).all()
    ]
    return {"items": items, "total": total, "page": page, "limit": limit}


def get_lettrage_stats():
    """Retourne les statistiques de lettrage : total, payés, en attente."""
    # Total lettrage (montant total des paiements lettragés)
    total_lettrage = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).select_from(Payment).scalar()
    
    # Factures payées (toutes les écritures liées aux paiements payés)
    payed_invoices = db.session.query(func.count(func.distinct(Invoice.id))).select_from(Invoice).join(Payment, Invoice.id == Payment.invoice_id).filter(Payment.status == InvoiceStatus.PAID).scalar()
    
    # Paiements en attente de lettrage (factures non payées ou partiellement payées)
    pending_lettrage = db.session.query(func.count(Payment.id)).select_from(Payment).filter(
        Payment.invoice_id != None
    ).scalar()
    
    return {
        "total_lettrage": float(total_lettrage or 0),
        "payed_invoices": int(payed_invoices or 0),
        "pending_lettrage": int(pending_lettrage or 0),
    }


def create_lettrage(data):
    """Crée un lettrage liant un paiement à une facture."""
    from app.models.billing import Payment, Invoice, Lettrage
    payment_id = data.get("payment_id")
    invoice_id = data.get("invoice_id")
    amount = data.get("amount")
    reference = data.get("reference")

    payment = db.session.get(Payment, payment_id)
    if not payment:
        raise NotFoundError("Paiement introuvable.", code="PAYMENT_NOT_FOUND")

    invoice = db.session.get(Invoice, invoice_id)
    if not invoice:
        raise NotFoundError("Facture introuvable.", code="INVOICE_NOT_FOUND")

    lettrage = Lettrage(
        payment_id=payment_id,
        invoice_id=invoice_id,
        amount=float(amount),
        reference=reference,
    )
    db.session.add(lettrage)

    payment.lettrage_reference = reference or invoice.reference
    db.session.add(payment)

    audit("create", "lettrages", "Lettrage", lettrage.id, new_values={
        "payment_id": payment_id, "invoice_id": invoice_id,
        "amount": float(amount), "reference": reference,
    })
    db.session.commit()
    return lettrage