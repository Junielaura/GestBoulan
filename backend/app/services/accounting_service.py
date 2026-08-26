from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import current_app
from marshmallow import ValidationError as MarshmallowValidationError
from sqlalchemy import func, case

from app.extensions import db
from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.utils.audit import audit
from app.models.accounting import (
    Account, AccountType, FiscalYear, AccountingPeriod, Journal,
    Tax, TaxRate, CustomerAccount, SupplierAccount, BankAccount, CashRegister,
    Expense, ExpenseCategory, CostCenter, JournalEntry, JournalEntryLine,
    EntryStatus, PeriodStatus, FiscalYearStatus, JournalType,
)
from app.schemas.accounting import (
    AccountCreateSchema, FiscalYearCreateSchema, AccountingPeriodCreateSchema,
    JournalCreateSchema, TaxRateCreateSchema,
)
from app.models.purchasing import PurchaseOrder, PurchaseOrderStatus
from app.models.stock import StockAdjustment


def _default_account_code(config_key, fallback):
    """Lit un code de compte comptable depuis la configuration, avec repli."""
    try:
        return current_app.config.get(config_key, fallback)
    except RuntimeError:
        return fallback


class AccountingService:
    """Service layer for accounting operations."""

    @staticmethod
    def _load_schema(schema, data):
        try:
            return schema.load(data)
        except MarshmallowValidationError as err:
            return {"errors": err.messages}, 400

    @staticmethod
    def create_account(data):
        """Create a new account."""
        schema = AccountCreateSchema()
        loaded = AccountingService._load_schema(schema, data)
        if isinstance(loaded, tuple):
            return loaded

        account = Account(**loaded)
        db.session.add(account)
        db.session.flush()
        audit("create", "accounting", "Account", account.id,
              new_values={"code": account.code, "name": account.name})
        db.session.commit()
        return account.to_dict(), 201

    @staticmethod
    def get_accounts(filters=None):
        """Get all accounts with optional filters."""
        query = Account.query.filter(Account.is_active == True)

        if filters:
            if filters.get("account_type"):
                query = query.filter(Account.account_type == filters["account_type"])
            if filters.get("search"):
                search = f"%{filters['search']}%"
                query = query.filter(
                    (Account.code.like(search)) | (Account.name.like(search))
                )

        return [a.to_dict() for a in query.all()], 200

    @staticmethod
    def create_fiscal_year(data):
        """Create a new fiscal year."""
        schema = FiscalYearCreateSchema()
        loaded = AccountingService._load_schema(schema, data)
        if isinstance(loaded, tuple):
            return loaded

        fy = FiscalYear(**loaded)
        db.session.add(fy)
        db.session.flush()
        audit("create", "accounting", "FiscalYear", fy.id,
              new_values={"code": fy.code, "name": fy.name})
        db.session.commit()
        return fy.to_dict(), 201

    @staticmethod
    def get_fiscal_years():
        """Get all fiscal years."""
        years = FiscalYear.query.all()
        return [y.to_dict() for y in years], 200

    @staticmethod
    def create_accounting_period(data):
        """Create a new accounting period."""
        schema = AccountingPeriodCreateSchema()
        loaded = AccountingService._load_schema(schema, data)
        if isinstance(loaded, tuple):
            return loaded

        period = AccountingPeriod(**loaded)
        db.session.add(period)
        db.session.flush()
        audit("create", "accounting", "AccountingPeriod", period.id,
              new_values={"code": period.code, "name": period.name})
        db.session.commit()
        return period.to_dict(), 201

    @staticmethod
    def get_accounting_periods(fiscal_year_id=None):
        """Get accounting periods, optionally filtered by fiscal year."""
        query = AccountingPeriod.query

        if fiscal_year_id:
            query = query.filter(AccountingPeriod.fiscal_year_id == fiscal_year_id)

        periods = query.order_by(AccountingPeriod.number).all()
        return [p.to_dict() for p in periods], 200

    @staticmethod
    def validate_period_closure(period_id):
        """Validate that a period can be closed (period exists and is open)."""
        from app.models.accounting import JournalEntry

        period = AccountingPeriod.query.get(period_id)
        if not period:
            return {"error": "Period not found"}, 404

        if period.is_closed:
            return {"error": "Period already closed"}, 400

        return {"message": "Period can be closed"}, 200

    @staticmethod
    def close_period(period_id):
        """Close an accounting period."""
        # Validation
        validation = AccountingService.validate_period_closure(period_id)
        if validation[1] != 200:
            return validation

        period = AccountingPeriod.query.get(period_id)
        old_values = {"is_closed": False, "status": period.status.value if hasattr(period.status, "value") else period.status}
        period.status = PeriodStatus.CLOSED
        period.is_closed = True
        audit("close_period", "accounting", "AccountingPeriod", period.id,
              old_values=old_values, new_values={"is_closed": True, "status": "cloturee"})
        db.session.commit()
        return period.to_dict(), 200

    @staticmethod
    def create_journal(data):
        """Create a new journal."""
        schema = JournalCreateSchema()
        loaded = AccountingService._load_schema(schema, data)
        if isinstance(loaded, tuple):
            return loaded

        journal = Journal(**loaded)
        db.session.add(journal)
        db.session.flush()
        audit("create", "accounting", "Journal", journal.id,
              new_values={"code": journal.code, "name": journal.name})
        db.session.commit()
        return journal.to_dict(), 201

    @staticmethod
    def get_journals(journal_type=None):
        """Get journals, optionally filtered by type."""
        query = Journal.query.filter(Journal.is_active == True)

        if journal_type:
            query = query.filter(Journal.journal_type == journal_type)

        journals = query.all()
        return [j.to_dict() for j in journals], 200

    # -- Tax Rate -- 
    @staticmethod
    def get_tax_rates():
        rates = TaxRate.query.filter(TaxRate.is_active == True).all()
        return [r.to_dict() for r in rates], 200

    @staticmethod
    def create_tax_rate(data):
        schema = TaxRateCreateSchema()
        loaded = AccountingService._load_schema(schema, data)
        if isinstance(loaded, tuple):
            return loaded

        rate = TaxRate(**loaded)
        db.session.add(rate)
        db.session.flush()
        audit("create", "accounting", "TaxRate", rate.id,
              new_values={"name": rate.name, "rate": str(rate.rate)})
        db.session.commit()
        return rate.to_dict(), 201

    # -- Customer / Supplier Accounts --
    @staticmethod
    def get_customer_accounts():
        accounts = CustomerAccount.query.all()
        return [a.to_dict() for a in accounts], 200

    @staticmethod
    def create_customer_account(data):
        ca = CustomerAccount(**data)
        db.session.add(ca)
        db.session.commit()
        return ca.to_dict(), 201

    @staticmethod
    def get_supplier_accounts():
        accounts = SupplierAccount.query.all()
        return [a.to_dict() for a in accounts], 200

    @staticmethod
    def create_supplier_account(data):
        sa = SupplierAccount(**data)
        db.session.add(sa)
        db.session.commit()
        return sa.to_dict(), 201

    # -- Bank Accounts --
    @staticmethod
    def get_bank_accounts():
        accounts = BankAccount.query.filter(BankAccount.is_active == True).all()
        return [a.to_dict() for a in accounts], 200

    @staticmethod
    def create_bank_account(data):
        ba = BankAccount(**data)
        db.session.add(ba)
        db.session.commit()
        return ba.to_dict(), 201

    # -- Cash Registers --
    @staticmethod
    def get_cash_registers():
        registers = CashRegister.query.filter(CashRegister.is_active == True).all()
        return [r.to_dict() for r in registers], 200

    @staticmethod
    def create_cash_register(data):
        cr = CashRegister(**data)
        db.session.add(cr)
        db.session.commit()
        return cr.to_dict(), 201

    # -- Expenses --
    @staticmethod
    def get_expenses():
        expenses = Expense.query.all()
        return [e.to_dict() for e in expenses], 200

    @staticmethod
    def create_expense(data):
        expense = Expense(**data)
        db.session.add(expense)
        db.session.commit()
        return expense.to_dict(), 201

    # -- Expense Categories --
    @staticmethod
    def get_expense_categories():
        categories = ExpenseCategory.query.filter(ExpenseCategory.is_active == True).all()
        return [c.to_dict() for c in categories], 200

    @staticmethod
    def create_expense_category(data):
        cat = ExpenseCategory(**data)
        db.session.add(cat)
        db.session.commit()
        return cat.to_dict(), 201

    # -- Cost Centers --
    @staticmethod
    def get_cost_centers():
        centers = CostCenter.query.filter(CostCenter.is_active == True).all()
        return [c.to_dict() for c in centers], 200

    @staticmethod
    def create_cost_center(data):
        cc = CostCenter(**data)
        db.session.add(cc)
        db.session.commit()
        return cc.to_dict(), 201

    @staticmethod
    def validate_debit_credit_balance(entries_data):
        """Validate that total debits equal total credits."""
        total_debits = Decimal("0")
        total_credits = Decimal("0")

        for entry in entries_data:
            debit = Decimal(str(entry.get("debit", 0) or 0))
            credit = Decimal(str(entry.get("credit", 0) or 0))
            total_debits += debit
            total_credits += credit

        if total_debits != total_credits:
            return {
                "error": "Débits et crédits non égaux",
                "total_debits": float(total_debits),
                "total_credits": float(total_credits),
                "difference": float(total_debits - total_credits),
            }, False

        return None, True

    @staticmethod
    def create_journal_entry(data):
        """Create a journal entry with line items."""
        from app.models.accounting import JournalEntryLine

        # Parse entries
        lines_data = data.get("lines", [])
        period_id = data.get("period_id")
        journal_id = data.get("journal_id")
        description = data.get("description", "")
        entry_date = data.get("entry_date", datetime.utcnow())

        # Validate debit/credit balance
        balance_error, is_balanced = AccountingService.validate_debit_credit_balance(lines_data)
        if not is_balanced:
            return {"error": balance_error}, 400

        # Get period and journal
        period = AccountingPeriod.query.get(period_id) if period_id else None
        journal = Journal.query.get(journal_id) if journal_id else None

        if not period:
            return {"error": "Période comptable introuvable"}, 404
        if not journal:
            return {"error": "Journal introuvable"}, 404

        if period.is_closed:
            raise ConflictError(
                "La période comptable est clôturée : création d'écriture impossible.",
                code="PERIOD_CLOSED",
            )

        # Create journal entry
        entry = JournalEntry(
            period_id=period_id,
            journal_id=journal_id,
            description=description,
            entry_date=entry_date,
            status=EntryStatus.DRAFT,
        )
        db.session.add(entry)
        db.session.flush()
        audit("create", "accounting", "JournalEntry", entry.id,
              new_values={"period_id": period_id, "journal_id": journal_id,
                          "description": description})

        # Create line items
        for line_data in lines_data:
            account_id = line_data.get("account_id")
            debit = Decimal(str(line_data.get("debit", 0) or 0))
            credit = Decimal(str(line_data.get("credit", 0) or 0))
            narration = line_data.get("narration", "")

            if not account_id:
                db.session.rollback()
                return {"error": "ID de compte manquant sur une ligne"}, 400

            if debit < 0 or credit < 0:
                db.session.rollback()
                return {"error": "Les montants ne peuvent pas être négatifs"}, 400

            line = JournalEntryLine(
                entry_id=entry.id,
                account_id=account_id,
                debit=debit,
                credit=credit,
                narration=narration,
            )
            db.session.add(line)

            # Account balances are computed from journal entries,
            # not stored directly on accounts to avoid denormalization.

        db.session.commit()
        return entry.to_dict(), 201

    @staticmethod
    def post_journal_entry(entry_id):
        """Post a journal entry (change status to POSTED)."""
        entry = JournalEntry.query.get(entry_id)
        if not entry:
            return {"error": "Entry not found"}, 404

        # Re-validate balance before posting
        # Collect all lines for this entry
        from app.models.accounting import JournalEntryLine
        lines = JournalEntryLine.query.filter_by(entry_id=entry_id).all()
        
        total_debits = sum(Decimal(str(l.debit or 0)) for l in lines)
        total_credits = sum(Decimal(str(l.credit or 0)) for l in lines)

        if total_debits != total_credits:
            return {
                "error": "Cannot post: debits and credits not balanced",
                "total_debits": float(total_debits),
                "total_credits": float(total_credits),
            }, 400

        entry.status = EntryStatus.POSTED
        audit("post", "accounting", "JournalEntry", entry.id,
              old_values={"status": "brouillon"}, new_values={"status": "postee"})
        db.session.commit()
        return entry.to_dict(), 200

    @staticmethod
    def cancel_journal_entry(entry_id):
        """Cancel a journal entry."""
        entry = JournalEntry.query.get(entry_id)
        if not entry:
            return {"error": "Entry not found"}, 404

        if entry.status == EntryStatus.POSTED:
            raise ConflictError(
                "Une écriture postée ne peut pas être annulée : effectuez une contre-passation.",
                code="ENTRY_ALREADY_POSTED",
            )

        old_status = entry.status.value if hasattr(entry.status, "value") else entry.status
        entry.status = EntryStatus.CANCELLED
        audit("cancel", "accounting", "JournalEntry", entry.id,
              old_values={"status": old_status}, new_values={"status": "annulee"})
        db.session.commit()
        return entry.to_dict(), 200

    @staticmethod
    def reverse_journal_entry(entry_id):
        """Create a reversing journal entry (contre-passation) for a posted entry."""
        from app.models.accounting import JournalEntryLine

        entry = JournalEntry.query.get(entry_id)
        if not entry:
            return {"error": "Entry not found"}, 404

        if entry.status != EntryStatus.POSTED:
            raise ConflictError(
                "Seule une écriture postée peut être contre-passée.",
                code="ENTRY_NOT_POSTED",
            )

        if entry.reversal_of_id is not None:
            raise ConflictError(
                "Cette écriture est déjà une contre-passation.",
                code="ENTRY_IS_REVERSAL",
            )

        existing_reversal = JournalEntry.query.filter_by(reversal_of_id=entry.id).first()
        if existing_reversal:
            raise ConflictError(
                "Cette écriture a déjà été contre-passée.",
                code="ALREADY_REVERSED",
            )

        reversal = JournalEntry(
            period_id=entry.period_id,
            journal_id=entry.journal_id,
            description=f"Contre-passation de l'écriture {entry.id}",
            entry_date=datetime.utcnow(),
            status=EntryStatus.POSTED,
            reversal_of_id=entry.id,
        )
        db.session.add(reversal)
        db.session.flush()

        for line in entry.lines:
            db.session.add(JournalEntryLine(
                entry_id=reversal.id,
                account_id=line.account_id,
                debit=line.credit,
                credit=line.debit,
                narration=f"Contre-passation: {line.narration or entry.description}",
            ))

        audit("reverse", "accounting", "JournalEntry", reversal.id,
              old_values={"reversal_of_id": None},
              new_values={"reversal_of_id": entry.id, "status": "postee"})
        db.session.commit()
        return reversal.to_dict(), 201

    @staticmethod
    def get_journal_entries(page=1, limit=20, status=None, period_id=None):
        """List journal entries, optionally filtered by status or period."""
        from app.models.accounting import JournalEntry

        query = JournalEntry.query
        if status:
            try:
                status_enum = EntryStatus(status)
            except ValueError:
                return {"error": "Statut invalide", "code": "INVALID_STATUS"}, 400
            query = query.filter(JournalEntry.status == status_enum)
        if period_id:
            query = query.filter(JournalEntry.period_id == period_id)

        total = query.count()
        items = [
            e.to_dict() for e in
            query.order_by(JournalEntry.entry_date.desc())
            .limit(limit).offset((page - 1) * limit).all()
        ]
        return {"items": items, "total": total, "page": page, "limit": limit}, 200

    @staticmethod
    def get_trial_balance(fiscal_year_id=None, period_id=None):
        """Generate trial balance report."""
        from app.models.accounting import JournalEntryLine, JournalEntry

        query = db.session.query(
            Account.code,
            Account.name,
            Account.account_type,
            db.func.sum(JournalEntryLine.debit).label("total_debit"),
            db.func.sum(JournalEntryLine.credit).label("total_credit"),
        ).outerjoin(JournalEntryLine, Account.id == JournalEntryLine.account_id)

        # Filter by period if specified
        if period_id:
            query = query.filter(JournalEntryLine.entry.has(JournalEntry.period_id == period_id))
        elif fiscal_year_id:
            query = query.filter(
                JournalEntryLine.entry.has(JournalEntry.period_id.in_(
                    db.session.query(AccountingPeriod.id).filter(
                        AccountingPeriod.fiscal_year_id == fiscal_year_id
                    )
                ))
            )

        # Only include posted entries
        query = query.filter(
            JournalEntryLine.entry.has(JournalEntry.status == EntryStatus.POSTED)
        )

        results = query.group_by(Account.id).all()

        report = []
        for row in results:
            account_code = row.code or ""
            account_name = row.name or ""
            account_type = row.account_type.value if row.account_type else None
            total_debit = float(row.total_debit or 0)
            total_credit = float(row.total_credit or 0)
            balance = total_debit - total_credit

            report.append({
                "code": account_code,
                "name": account_name,
                "account_type": account_type,
                "total_debit": total_debit,
                "total_credit": total_credit,
                "balance": balance,
            })

        # Add totals
        total_debits_all = sum(r["total_debit"] for r in report)
        total_credits_all = sum(r["total_credit"] for r in report)

        report.append({
            "code": "",
            "name": "TOTALS",
            "account_type": "",
            "total_debit": total_debits_all,
            "total_credit": total_credits_all,
            "balance": total_debits_all - total_credits_all,
        })

        return report, 200

    @staticmethod
    def get_general_ledger(account_id=None, period_id=None):
        """Generate general ledger report."""
        from app.models.accounting import JournalEntryLine, JournalEntry

        query = db.session.query(
            JournalEntry.id.label("entry_id"),
            JournalEntry.entry_date,
            Journal.code.label("journal_code"),
            Journal.name.label("journal_name"),
            JournalEntry.description,
            Account.code.label("account_code"),
            Account.name.label("account_name"),
            JournalEntryLine.debit,
            JournalEntryLine.credit,
            JournalEntryLine.narration,
        ).select_from(JournalEntryLine).join(
            JournalEntry, JournalEntryLine.entry_id == JournalEntry.id
        ).join(
            Account, JournalEntryLine.account_id == Account.id
        ).join(
            Journal, JournalEntry.journal_id == Journal.id
        )

        if account_id:
            query = query.filter(JournalEntryLine.account_id == account_id)

        if period_id:
            query = query.filter(JournalEntry.period_id == period_id)

        query = query.filter(JournalEntry.status == EntryStatus.POSTED)
        query = query.order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc())

        results = query.all()

        ledger = []
        for row in results:
            ledger.append({
                "entry_id": row.entry_id,
                "date": row.entry_date.isoformat() if row.entry_date else None,
                "journal_code": row.journal_code,
                "journal_name": row.journal_name,
                "description": row.description,
                "account_code": row.account_code,
                "account_name": row.account_name,
                "debit": float(row.debit) if row.debit else 0,
                "credit": float(row.credit) if row.credit else 0,
                "narration": row.narration,
            })

        return ledger, 200

    @staticmethod
    def get_balance_sheet(fiscal_year_id=None):
        """Generate balance sheet report (ACTIF = DETTE + CAPITAL)."""
        from app.models.accounting import JournalEntryLine

        if fiscal_year_id:
            periods = AccountingPeriod.query.filter(
                AccountingPeriod.fiscal_year_id == fiscal_year_id
            ).all()
            period_ids = [p.id for p in periods]
        else:
            # Get current fiscal year periods
            periods = AccountingPeriod.query.filter_by(is_closed=False).all()
            period_ids = [p.id for p in periods]

        # Get account balances as of the period end
        # Use posted entries to calculate balances
        from sqlalchemy import func

        # Get all active accounts
        accounts = Account.query.filter(Account.is_active == True).all()

        # Calculate balances from posted journal entries
        report = []
        for account in accounts:
            # Sum debits and credits from posted entries
            result = db.session.query(
                func.sum(JournalEntryLine.debit).label("total_debit"),
                func.sum(JournalEntryLine.credit).label("total_credit"),
            ).filter(
                JournalEntryLine.account_id == account.id,
                JournalEntryLine.entry.has(JournalEntry.status == EntryStatus.POSTED),
            ).first()

            total_debit = float(result.total_debit or 0)
            total_credit = float(result.total_credit or 0)
            balance = total_debit - total_credit

            report.append({
                "code": account.code,
                "name": account.name,
                "account_type": account.account_type.value,
                "debit_balance": total_debit,
                "credit_balance": total_credit,
                "final_balance": balance,
            })

        # Calculate totals by type
        totals = {"ACTIF": 0, "DETTE": 0, "CAPITAL": 0, "REVENUS": 0, "DEPENSE": 0}
        for item in report:
            atype = item["account_type"]
            if atype in totals:
                if atype in ("ACTIF", "DEPENSE"):  # ACTIF and DEPENSE have debit balances
                    totals[atype] += item["debit_balance"]
                else:  # DETTE, CAPITAL, REVENUS have credit balances
                    totals[atype] += item["credit_balance"]

        return {
            "report": report,
            "totals": totals,
            "balance_check": totals["ACTIF"] - (totals["DETTE"] + totals["CAPITAL"]),
        }, 200

    @staticmethod
    def get_income_statement(fiscal_year_id=None):
        """Generate income statement (compte de résultat)."""
        from app.models.accounting import JournalEntryLine

        if fiscal_year_id:
            periods = AccountingPeriod.query.filter(
                AccountingPeriod.fiscal_year_id == fiscal_year_id
            ).all()
        else:
            periods = AccountingPeriod.query.filter_by(is_closed=False).all()

        # Revenue accounts (REVENUE type) - credit balance means income
        # Expense accounts (EXPENSE type) - debit balance means expense

        revenue_result = db.session.query(
            func.sum(
                case(
                    (Account.account_type == AccountType.REVENUE, JournalEntryLine.credit),
                    else_=0,
                )
            ).label("revenue"),
            func.sum(
                case(
                    (Account.account_type == AccountType.REVENUE, JournalEntryLine.debit),
                    else_=0,
                )
            ).label("revenue_deductions"),
        ).select_from(JournalEntryLine).join(
            JournalEntry, JournalEntryLine.entry_id == JournalEntry.id
        ).join(
            Account, JournalEntryLine.account_id == Account.id
        ).filter(
            Account.account_type == AccountType.REVENUE,
            JournalEntry.status == EntryStatus.POSTED,
            JournalEntry.period_id.in_([p.id for p in periods]),
        ).first()

        expense_result = db.session.query(
            func.sum(
                case(
                    (Account.account_type == AccountType.EXPENSE, JournalEntryLine.debit),
                    else_=0,
                )
            ).label("expense"),
            func.sum(
                case(
                    (Account.account_type == AccountType.EXPENSE, JournalEntryLine.credit),
                    else_=0,
                )
            ).label("expense_deductions"),
        ).select_from(JournalEntryLine).join(
            JournalEntry, JournalEntryLine.entry_id == JournalEntry.id
        ).join(
            Account, JournalEntryLine.account_id == Account.id
        ).filter(
            Account.account_type == AccountType.EXPENSE,
            JournalEntry.status == EntryStatus.POSTED,
            JournalEntry.period_id.in_([p.id for p in periods]),
        ).first()

        revenue = float(revenue_result.revenue or 0)
        expenses = float(expense_result.expense or 0)
        net_income = revenue - expenses

        return {
            "revenue": revenue,
            "expenses": expenses,
            "net_income": net_income,
            "periods_covered": [p.to_dict() for p in periods],
        }, 200

    @staticmethod
    def generate_entry_from_invoice(invoice_id):
        """Génère et poste l'écriture comptable d'une facture (client OU fournisseur)."""
        from app.models.billing import Invoice, InvoiceStatus, InvoiceType

        invoice = db.session.get(Invoice, invoice_id)
        if not invoice:
            return {"error": "Facture introuvable"}, 404

        if invoice.status in (InvoiceStatus.DRAFT, InvoiceStatus.CANCELLED):
            return {"error": "La facture doit être émise avant génération de l'écriture"}, 400

        if invoice.invoice_type == InvoiceType.FOURNISSEUR:
            return AccountingService._entry_from_supplier_invoice(invoice)
        return AccountingService._entry_from_customer_invoice(invoice)

    @staticmethod
    def _entry_from_customer_invoice(invoice):
        journal = Journal.query.filter_by(journal_type=JournalType.SALES).first()
        if not journal:
            return {"error": "Aucun journal de ventes configuré"}, 404

        period = AccountingPeriod.query.filter_by(is_closed=False).order_by(
            AccountingPeriod.number.desc()
        ).first()
        if not period:
            return {"error": "Aucune période comptable ouverte"}, 400

        customer_account_id = AccountingService._ensure_customer_account(invoice.customer_id)

        revenue_acc = Account.query.filter(
            Account.account_type == AccountType.REVENUE, Account.is_active == True
        ).first()
        if not revenue_acc:
            revenue_acc = Account(
                code=_default_account_code("ACCOUNTING_SALES_CODE", "700"),
                name="Ventes de marchandises",
                account_type=AccountType.REVENUE,
            )
            db.session.add(revenue_acc)
            db.session.flush()

        total_amount = float(invoice.total_amount or 0)
        lines = [
            {
                "account_id": customer_account_id,
                "debit": total_amount,
                "credit": 0,
                "narration": f"Facture {invoice.reference} - Vente de marchandises",
            },
            {
                "account_id": revenue_acc.id,
                "debit": 0,
                "credit": total_amount,
                "narration": f"Revenus de vente - Facture {invoice.reference}",
            },
        ]
        return AccountingService._post_invoice_entry(invoice, journal, period, lines)

    @staticmethod
    def _entry_from_supplier_invoice(invoice):
        journal = Journal.query.filter_by(journal_type=JournalType.PURCHASE).first()
        if not journal:
            return {"error": "Aucun journal d'achats configuré"}, 404

        period = AccountingPeriod.query.filter_by(is_closed=False).order_by(
            AccountingPeriod.number.desc()
        ).first()
        if not period:
            return {"error": "Aucune période comptable ouverte"}, 400

        supplier_account_id = AccountingService._ensure_supplier_account(invoice.supplier_id)

        purchase_acc = Account.query.filter(
            Account.account_type == AccountType.EXPENSE, Account.is_active == True
        ).first()
        if not purchase_acc:
            purchase_acc = Account(
                code=_default_account_code("ACCOUNTING_PURCHASE_CODE", "601"),
                name="Achats de marchandises",
                account_type=AccountType.EXPENSE,
            )
            db.session.add(purchase_acc)
            db.session.flush()

        total_amount = float(invoice.total_amount or 0)
        lines = [
            {
                "account_id": purchase_acc.id,
                "debit": total_amount,
                "credit": 0,
                "narration": f"Facture fournisseur {invoice.reference} - Achats",
            },
            {
                "account_id": supplier_account_id,
                "debit": 0,
                "credit": total_amount,
                "narration": f"Dette fournisseur - Facture {invoice.reference}",
            },
        ]
        return AccountingService._post_invoice_entry(invoice, journal, period, lines)

    @staticmethod
    def _ensure_customer_account(customer_id):
        ca = CustomerAccount.query.filter_by(customer_id=customer_id).first()
        if ca:
            return ca.account_id
        from app.models.sales import Customer
        customer = db.session.get(Customer, customer_id)
        code = f"411-{getattr(customer, 'code', None) or customer_id}"
        acc = Account.query.filter_by(code=code).first()
        if not acc:
            name = f"Client {getattr(customer, 'name', None) or customer_id}"
            acc = Account(code=code, name=name, account_type=AccountType.ASSET, is_active=True)
            db.session.add(acc)
            db.session.flush()
        ca = CustomerAccount(customer_id=customer_id, account_id=acc.id, is_primary=True)
        db.session.add(ca)
        db.session.flush()
        return acc.id

    @staticmethod
    def _ensure_supplier_account(supplier_id):
        sa = SupplierAccount.query.filter_by(supplier_id=supplier_id).first()
        if sa:
            return sa.account_id
        from app.models.purchasing import Supplier
        supplier = db.session.get(Supplier, supplier_id)
        code = f"401-{getattr(supplier, 'code', None) or supplier_id}"
        acc = Account.query.filter_by(code=code).first()
        if not acc:
            name = f"Fournisseur {getattr(supplier, 'raison_sociale', None) or getattr(supplier, 'name', None) or supplier_id}"
            acc = Account(code=code, name=name, account_type=AccountType.LIABILITY, is_active=True)
            db.session.add(acc)
            db.session.flush()
        sa = SupplierAccount(supplier_id=supplier_id, account_id=acc.id, is_primary=True)
        db.session.add(sa)
        db.session.flush()
        return acc.id

    @staticmethod
    def _post_invoice_entry(invoice, journal, period, lines):
        entry_data = {
            "period_id": period.id,
            "journal_id": journal.id,
            "description": f"Entrée de la facture {invoice.reference}",
            "entry_date": invoice.issue_date or datetime.utcnow(),
            "lines": lines,
        }
        result = AccountingService.create_journal_entry(entry_data)
        if isinstance(result, tuple) and result[1] != 201:
            return result
        entry_id = result[0]["id"]
        post_result = AccountingService.post_journal_entry(entry_id)
        if isinstance(post_result, tuple) and post_result[1] != 200:
            return post_result
        return {
            "message": "Écriture comptable générée et postée depuis la facture",
            "entry_id": entry_id,
            "invoice_id": invoice.id,
        }, 201

    @staticmethod
    def generate_entry_from_payment(payment_id):
        """Génère et poste l'écriture de règlement d'un paiement (client OU fournisseur)."""
        from app.models.billing import Payment, Invoice, InvoiceType

        payment = db.session.get(Payment, payment_id)
        if not payment:
            return {"error": "Paiement introuvable"}, 404
        invoice = db.session.get(Invoice, payment.invoice_id)
        if not invoice:
            return {"error": "Facture introuvable"}, 404

        period = AccountingPeriod.query.filter_by(is_closed=False).order_by(
            AccountingPeriod.number.desc()
        ).first()
        if not period:
            return {"error": "Aucune période comptable ouverte"}, 400

        pay_account = AccountingService._resolve_payment_account(payment.payment_method_id)
        if pay_account is None:
            return {"error": "Aucun compte de règlement (banque/caisse) configuré"}, 400

        if invoice.invoice_type == InvoiceType.FOURNISSEUR:
            return AccountingService._post_supplier_payment_entry(invoice, payment, period, pay_account)
        return AccountingService._post_customer_payment_entry(invoice, payment, period, pay_account)

    @staticmethod
    def _resolve_payment_account(payment_method_id):
        from app.models.billing import PaymentMethod, PaymentMethodType
        pm = db.session.get(PaymentMethod, payment_method_id)
        is_cash = pm is not None and pm.code == PaymentMethodType.ESPECE.value
        pay_type = AccountType.CASH if is_cash else AccountType.ASSET
        pay_acc = Account.query.filter(
            Account.account_type == pay_type, Account.is_active == True
        ).first()
        if not pay_acc:
            pay_acc = Account.query.filter(
                Account.account_type == AccountType.ASSET, Account.is_active == True
            ).first()
        if not pay_acc:
            pay_acc = Account(
                code=_default_account_code("ACCOUNTING_BANK_CODE", "512"),
                name="Banque - Compte courant",
                account_type=AccountType.ASSET,
            )
            db.session.add(pay_acc)
            db.session.flush()
        return pay_acc.id

    @staticmethod
    def _post_customer_payment_entry(invoice, payment, period, pay_account):
        customer_account_id = AccountingService._ensure_customer_account(invoice.customer_id)
        amount = float(payment.amount or 0)
        journal = Journal.query.filter_by(journal_type=JournalType.BANK).first() \
            or Journal.query.filter_by(journal_type=JournalType.CASH).first() \
            or Journal.query.filter_by(journal_type=JournalType.GENERAL).first()
        if not journal:
            return {"error": "Aucun journal de règlement configuré"}, 404
        lines = [
            {
                "account_id": pay_account,
                "debit": amount,
                "credit": 0,
                "narration": f"Règlement facture {invoice.reference}",
            },
            {
                "account_id": customer_account_id,
                "debit": 0,
                "credit": amount,
                "narration": f"Diminution de la créance - Facture {invoice.reference}",
            },
        ]
        return AccountingService._post_payment_entry(invoice, payment, period, journal, lines)

    @staticmethod
    def _post_supplier_payment_entry(invoice, payment, period, pay_account):
        supplier_account_id = AccountingService._ensure_supplier_account(invoice.supplier_id)
        amount = float(payment.amount or 0)
        journal = Journal.query.filter_by(journal_type=JournalType.BANK).first() \
            or Journal.query.filter_by(journal_type=JournalType.CASH).first() \
            or Journal.query.filter_by(journal_type=JournalType.GENERAL).first()
        if not journal:
            return {"error": "Aucun journal de règlement configuré"}, 404
        lines = [
            {
                "account_id": supplier_account_id,
                "debit": amount,
                "credit": 0,
                "narration": f"Règlement facture fournisseur {invoice.reference}",
            },
            {
                "account_id": pay_account,
                "debit": 0,
                "credit": amount,
                "narration": f"Sortie de trésorerie - Facture {invoice.reference}",
            },
        ]
        return AccountingService._post_payment_entry(invoice, payment, period, journal, lines)

    @staticmethod
    def _post_payment_entry(invoice, payment, period, journal, lines):
        entry_data = {
            "period_id": period.id,
            "journal_id": journal.id,
            "description": f"Règlement facture {invoice.reference}",
            "entry_date": payment.payment_date or datetime.utcnow(),
            "lines": lines,
        }
        result = AccountingService.create_journal_entry(entry_data)
        if isinstance(result, tuple) and result[1] != 201:
            return result
        entry_id = result[0]["id"]
        post_result = AccountingService.post_journal_entry(entry_id)
        if isinstance(post_result, tuple) and post_result[1] != 200:
            return post_result
        return {
            "message": "Écriture de règlement générée et postée",
            "entry_id": entry_id,
            "payment_id": payment.id,
        }, 201

    @staticmethod
    def generate_entry_from_expense(expense_id):
        """Automated journal entry generation from an expense."""
        expense = Expense.query.get(expense_id)
        if not expense:
            return {"error": "Expense not found"}, 404

        # Get the journal for expenses/banking
        journal = Journal.query.filter_by(journal_type=JournalType.BANK).first()
        if not journal:
            journal = Journal.query.filter_by(journal_type=JournalType.GENERAL).first()

        # Get the accounting period
        period = AccountingPeriod.query.filter_by(is_closed=False).order_by(
            AccountingPeriod.number.desc()
        ).first()
        if not period:
            return {"error": "No open accounting period"}, 400

        # Find the expense account
        expense_acc = ExpenseCategory.query.get(expense.category_id) if expense.category_id else None

        # Find or create the expense account
        expense_acc_obj = Account.query.filter(
            Account.account_type == AccountType.EXPENSE,
            Account.is_active == True,
        ).first()

        if not expense_acc_obj:
            from marshmallow import Schema, fields, validate

            class ExpenseAccountCreateSchema(Schema):
                code = fields.String(required=True, validate=validate.Length(min=1, max=20))
                name = fields.String(required=True, validate=validate.Length(min=1, max=120))
                account_type = fields.String(
                    required=True,
                    validate=validate.OneOf(["ACTIF", "DETTE", "CAPITAL", "REVENUS", "DEPENSE"]),
                )

            expense_data = ExpenseAccountCreateSchema().load({
                "code": _default_account_code("ACCOUNTING_EXPENSE_CODE", "600"),
                "name": f"Divers - {expense.name}",
                "account_type": "DEPENSE",
            })
            expense_acc_obj = Account(**expense_data)
            db.session.add(expense_acc_obj)
            db.session.commit()

        # Find the payment account (bank or cash)
        payment_account = None
        bank_acc = BankAccount.query.filter(BankAccount.is_active == True).first()
        if bank_acc:
            payment_account = bank_acc.id

        if not payment_account:
            cash_acc = CashRegister.query.filter(CashRegister.is_active == True).first()
            if cash_acc:
                payment_account = cash_acc.id

        if not payment_account:
            return {"error": "Aucun compte de paiement (banque/caisse) configuré"}, 400

        # Determine the debit/credit based on expense account type
        # EXPENSE accounts: debit increases, credit decreases
        # Payment (bank/cash): credit decreases bank, debit decreases cash

        lines = [
            {
                "account_id": expense_acc_obj.id,
                "debit": float(expense.amount or 0),
                "credit": 0,
                "narration": f"Dépense: {expense.name} - {expense.description or ''}",
            },
            {
                "account_id": payment_account,
                "debit": 0,
                "credit": float(expense.amount or 0),
                "narration": f"Réglement de la dépense: {expense.name}",
            },
        ]

        # Create the journal entry
        entry_data = {
            "period_id": period.id,
            "journal_id": journal.id,
            "description": f"Entrée de dépense: {expense.name}",
            "entry_date": expense.date or datetime.utcnow(),
            "lines": lines,
        }

        result = AccountingService.create_journal_entry(entry_data)
        if isinstance(result, tuple) and result[1] != 201:
            return result

        # Post the entry
        entry_id = result[0]["id"]
        post_result = AccountingService.post_journal_entry(entry_id)
        if isinstance(post_result, tuple) and post_result[1] != 200:
            return post_result

        return {
            "message": "Journal entry generated and posted from expense",
            "entry_id": entry_id,
            "expense_id": expense_id,
        }, 201