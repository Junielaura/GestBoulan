import enum

from datetime import datetime, timezone

from app.extensions import db
from app.models.base import TimestampMixin


class InvoiceStatus(str, enum.Enum):
    DRAFT = "brouillon"
    ISSUED = "emise"
    PARTIALLY_PAID = "partiellement_payee"
    PAID = "payee"
    OVERDUE = "en_retard"
    CANCELLED = "annulee"


class InvoiceType(str, enum.Enum):
    CLIENT = "client"
    FOURNISSEUR = "fournisseur"


class PaymentMethodType(str, enum.Enum):
    ESPECE = "espece"
    CARTE_BANCAIRE = "carte_bancaire"
    VIREM = "virement"
    CHETQUE = "cheque"
    AUTRE = "autre"


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    invoice_type = db.Column(
        db.Enum(InvoiceType), nullable=False,
    )
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customers.id"), nullable=True, index=True
    )
    supplier_id = db.Column(
        db.Integer, db.ForeignKey("suppliers.id"), nullable=True, index=True
    )
    status = db.Column(
        db.Enum(InvoiceStatus), nullable=False, default=InvoiceStatus.DRAFT
    )
    issue_date = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    due_date = db.Column(db.DateTime(timezone=True), nullable=True)
    payment_date = db.Column(db.DateTime(timezone=True), nullable=True)
    subtotal = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    tax_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    discount_amount = db.Column(db.Numeric(14, 2), nullable=True, default=0)
    notes = db.Column(db.Text, nullable=True)
    cancelled_at = db.Column(db.DateTime(timezone=True), nullable=True)

    customer = db.relationship("Customer", lazy="selectin")
    supplier = db.relationship("Supplier", lazy="selectin")
    items = db.relationship(
        "InvoiceItem", backref="invoice", lazy="selectin", cascade="all, delete-orphan"
    )
    payments = db.relationship(
        "Payment", backref="invoice", lazy="selectin", cascade="all, delete-orphan",
        foreign_keys="Payment.invoice_id"
    )
    credit_note = db.relationship(
        "CreditNote", backref="invoice", uselist=False,
        cascade="all, delete-orphan", foreign_keys="CreditNote.invoice_id"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "invoice_type": self.invoice_type.value,
            "status": self.status.value,
            "issue_date": self.issue_date.isoformat() if self.issue_date else None,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "payment_date": self.payment_date.isoformat() if self.payment_date else None,
            "subtotal": float(self.subtotal or 0),
            "tax_amount": float(self.tax_amount or 0),
            "total_amount": float(self.total_amount or 0),
            "discount_amount": float(self.discount_amount or 0),
            "notes": self.notes,
            "customer_id": self.customer_id,
            "supplier_id": self.supplier_id,
            "paid_at": self.payment_date.isoformat() if self.payment_date else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
        }


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(
        db.Integer, db.ForeignKey("invoices.id"), nullable=False, index=True
    )
    description = db.Column(db.String(200), nullable=False)
    quantity = db.Column(db.Numeric(14, 2), nullable=False)
    unit_price = db.Column(db.Numeric(14, 2), nullable=False)
    discount_percent = db.Column(db.Numeric(5, 2), nullable=True, default=0)
    unit_total = db.Column(db.Numeric(14, 2), nullable=False)


class PaymentMethod(db.Model):
    __tablename__ = "payment_methods"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    label = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "is_active": self.is_active,
        }


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    invoice_id = db.Column(
        db.Integer, db.ForeignKey("invoices.id"), nullable=False, index=True
    )
    payment_method_id = db.Column(
        db.Integer, db.ForeignKey("payment_methods.id"), nullable=False, index=True
    )
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    payment_date = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    transaction_id = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    lettrage_reference = db.Column(
        db.String(40), nullable=True,
        info="Référence de lettrage pour liaison avec la facture"
    )
    idempotency_key = db.Column(
        db.String(100), nullable=True,
        unique=True,
        info="Clé d'idempotence pour éviter les doubles soumissions"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "invoice_id": self.invoice_id,
            "payment_method_id": self.payment_method_id,
            "amount": float(self.amount or 0),
            "payment_date": self.payment_date.isoformat() if self.payment_date else None,
            "transaction_id": self.transaction_id,
            "notes": self.notes,
            "lettrage_reference": self.lettrage_reference,
            "idempotency_key": self.idempotency_key,
        }


class Lettrage(db.Model):
    __tablename__ = "lettrages"

    id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(
        db.Integer, db.ForeignKey("payments.id"), nullable=False, index=True
    )
    invoice_id = db.Column(
        db.Integer, db.ForeignKey("invoices.id"), nullable=False, index=True
    )
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    reference = db.Column(db.String(40), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "payment_id": self.payment_id,
            "invoice_id": self.invoice_id,
            "amount": float(self.amount or 0),
            "reference": self.reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CreditNote(db.Model):
    __tablename__ = "credit_notes"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    invoice_id = db.Column(
        db.Integer, db.ForeignKey("invoices.id"), nullable=False, index=True
    )
    type = db.Column(db.String(20), nullable=False, default="avoir_client")
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    issue_date = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    reason = db.Column(db.Text, nullable=True)
    used_by_payment_id = db.Column(
        db.Integer, db.ForeignKey("payments.id"), nullable=True, index=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "invoice_id": self.invoice_id,
            "type": self.type,
            "amount": float(self.amount or 0),
            "issue_date": self.issue_date.isoformat() if self.issue_date else None,
            "reason": self.reason,
            "used_by_payment_id": self.used_by_payment_id,
        }