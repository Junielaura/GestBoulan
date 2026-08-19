from datetime import datetime, timezone

import enum

from app.extensions import db
from app.models.base import TimestampMixin
from app.models.reference import SoftDeleteMixin


# Account balance tracking is computed from journal entries,
# not stored directly on the Account model to avoid
# denormalization and consistency issues.


class AccountType(str, enum.Enum):
    ASSET = "ACTIF"
    LIABILITY = "DETTE"
    EQUITY = "CAPITAL"
    REVENUE = "REVENUS"
    EXPENSE = "DEPENSE"


class JournalType(str, enum.Enum):
    GENERAL = "GENERAL"
    PURCHASE = "ACHAT"
    SALES = "VENTE"
    BANK = "BANQUE"
    CASH = "CAISSE"


class EntryStatus(str, enum.Enum):
    DRAFT = "brouillon"
    POSTED = "postee"
    CANCELLED = "annulee"


class PeriodStatus(str, enum.Enum):
    OPEN = "ouverte"
    CLOSED = "fermee"


class FiscalYearStatus(str, enum.Enum):
    OPEN = "ouverte"
    CLOSED = "cloturee"


class ThirdPartyType(str, enum.Enum):
    CUSTOMER = "client"
    SUPPLIER = "fournisseur"


class Account(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "accounts"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    account_type = db.Column(
        db.Enum(AccountType), nullable=False,
    )
    description = db.Column(db.Text, nullable=True)
    parent_id = db.Column(
        db.Integer, db.ForeignKey("accounts.id"), nullable=True, index=True
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "account_type": self.account_type.value,
            "description": self.description,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class FiscalYear(db.Model):
    __tablename__ = "fiscal_years"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.DateTime(timezone=True), nullable=False)
    end_date = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(
        db.Enum(FiscalYearStatus), nullable=False, default=FiscalYearStatus.OPEN,
    )
    is_closed = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "status": self.status.value,
            "is_closed": self.is_closed,
        }


class AccountingPeriod(db.Model):
    __tablename__ = "accounting_periods"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    fiscal_year_id = db.Column(
        db.Integer, db.ForeignKey("fiscal_years.id"), nullable=False, index=True
    )
    number = db.Column(db.Integer, nullable=False)
    start_date = db.Column(db.DateTime(timezone=True), nullable=False)
    end_date = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(
        db.Enum(PeriodStatus), nullable=False, default=PeriodStatus.OPEN,
    )
    is_closed = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "fiscal_year_id": self.fiscal_year_id,
            "number": self.number,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "status": self.status.value,
            "is_closed": self.is_closed,
        }


class Journal(db.Model):
    __tablename__ = "journals"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    journal_type = db.Column(
        db.Enum(JournalType), nullable=False,
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "journal_type": self.journal_type.value,
            "is_active": self.is_active,
        }


class JournalEntryLine(db.Model):
    __tablename__ = "journal_entry_lines"

    id = db.Column(db.Integer, primary_key=True)
    entry_id = db.Column(
        db.Integer, db.ForeignKey("journal_entries.id"), nullable=False, index=True
    )
    account_id = db.Column(
        db.Integer, db.ForeignKey("accounts.id"), nullable=False, index=True
    )
    debit = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    credit = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    narration = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "entry_id": self.entry_id,
            "account_id": self.account_id,
            "debit": float(self.debit) if self.debit else 0,
            "credit": float(self.credit) if self.credit else 0,
            "narration": self.narration,
        }


class JournalEntry(db.Model):
    __tablename__ = "journal_entries"

    id = db.Column(db.Integer, primary_key=True)
    period_id = db.Column(
        db.Integer, db.ForeignKey("accounting_periods.id"), nullable=False, index=True
    )
    journal_id = db.Column(
        db.Integer, db.ForeignKey("journals.id"), nullable=False, index=True
    )
    description = db.Column(db.String(200), nullable=True)
    entry_date = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    status = db.Column(
        db.Enum(EntryStatus), nullable=False, default=EntryStatus.DRAFT,
    )
    reversal_of_id = db.Column(
        db.Integer, db.ForeignKey("journal_entries.id"), nullable=True, index=True
    )

    # Relationships
    period = db.relationship("AccountingPeriod", backref="journal_entries")
    journal = db.relationship("Journal", backref="journal_entries")
    lines = db.relationship("JournalEntryLine", backref="entry", lazy="selectin")
    reversal_of = db.relationship("JournalEntry", remote_side=[id], backref="reversals")

    def to_dict(self):
        return {
            "id": self.id,
            "period_id": self.period_id,
            "journal_id": self.journal_id,
            "description": self.description,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "status": self.status.value,
            "reversal_of_id": self.reversal_of_id,
        }


class Tax(str, enum.Enum):
    VAT_0 = "TVA 0%"
    VAT_5 = "TVA 5%"
    VAT_10 = "TVA 10%"
    VAT_20 = "TVA 20%"


class TaxRate(db.Model):
    __tablename__ = "tax_rates"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    rate = db.Column(db.Numeric(5, 2), nullable=False)
    tax_type = db.Column(db.Enum(Tax), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    valid_from = db.Column(db.DateTime(timezone=True), nullable=True)
    valid_to = db.Column(db.DateTime(timezone=True), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "rate": float(self.rate),
            "tax_type": self.tax_type.value,
            "is_active": self.is_active,
        }


class CustomerAccount(db.Model):
    __tablename__ = "customer_accounts"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customers.id"), nullable=False, index=True
    )
    account_id = db.Column(
        db.Integer, db.ForeignKey("accounts.id"), nullable=False, index=True
    )
    is_primary = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "account_id": self.account_id,
            "is_primary": self.is_primary,
        }


class SupplierAccount(db.Model):
    __tablename__ = "supplier_accounts"

    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(
        db.Integer, db.ForeignKey("suppliers.id"), nullable=False, index=True
    )
    account_id = db.Column(
        db.Integer, db.ForeignKey("accounts.id"), nullable=False, index=True
    )
    is_primary = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "supplier_id": self.supplier_id,
            "account_id": self.account_id,
            "is_primary": self.is_primary,
        }


class BankAccount(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "bank_accounts"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    account_number = db.Column(db.String(50), nullable=True)
    bank_name = db.Column(db.String(120), nullable=True)
    initial_balance = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    current_balance = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "account_number": self.account_number,
            "bank_name": self.bank_name,
            "initial_balance": float(self.initial_balance or 0),
            "current_balance": float(self.current_balance or 0),
            "is_active": self.is_active,
        }


class CashRegister(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "cash_registers"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    initial_balance = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    current_balance = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "initial_balance": float(self.initial_balance or 0),
            "current_balance": float(self.current_balance or 0),
            "is_active": self.is_active,
        }


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    category_id = db.Column(
        db.Integer, db.ForeignKey("expense_categories.id"), nullable=True, index=True
    )
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    date = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    description = db.Column(db.Text, nullable=True)
    is_validated = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "category_id": self.category_id,
            "amount": float(self.amount or 0),
            "date": self.date.isoformat() if self.date else None,
            "is_validated": self.is_validated,
        }


class ExpenseCategory(db.Model):
    __tablename__ = "expense_categories"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "is_active": self.is_active,
        }


class CostCenter(db.Model):
    __tablename__ = "cost_centers"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "is_active": self.is_active,
        }