from flask import Blueprint, request, jsonify

from app.permissions.rbac import require_permission
from app.schemas.accounting import (
    AccountSchema, AccountCreateSchema,
    FiscalYearSchema, FiscalYearCreateSchema,
    AccountingPeriodSchema, AccountingPeriodCreateSchema,
    JournalSchema, JournalCreateSchema,
    TaxSchema, TaxRateSchema, TaxRateCreateSchema,
    CustomerAccountSchema, CustomerAccountCreateSchema,
    SupplierAccountSchema, SupplierAccountCreateSchema,
    BankAccountSchema, BankAccountCreateSchema,
    CashRegisterSchema, CashRegisterCreateSchema,
    ExpenseSchema, ExpenseCreateSchema,
    ExpenseCategorySchema, ExpenseCategoryCreateSchema,
    CostCenterSchema, CostCenterCreateSchema,
)
from app.services.accounting_service import AccountingService
from app.models.accounting import AccountType, Tax


def build_accounting_blueprint():
    bp = Blueprint("accounting", __name__, url_prefix="/accounting")

    # -- Account Type Routes (enum) --
    @bp.route("/account-types", methods=["GET"])
    @require_permission("accounting.read")
    def list_account_types():
        items = [{"code": t.name, "name": t.value} for t in AccountType]
        return jsonify({"items": items, "total": len(items), "page": 1, "limit": len(items)}), 200

    # -- Account Routes --
    @bp.route("/accounts", methods=["GET"])
    @require_permission("accounting.read")
    def list_accounts():
        filters = request.args.to_dict() or None
        accounts, _ = AccountingService.get_accounts(filters)
        return jsonify(accounts), 200

    @bp.route("/accounts", methods=["POST"])
    @require_permission("accounting.create")
    def create_account():
        data = request.get_json(silent=True) or {}
        account, status = AccountingService.create_account(data)
        return jsonify(account), status

    # -- Fiscal Year Routes --
    @bp.route("/fiscal-years", methods=["GET"])
    @require_permission("accounting.read")
    def list_fiscal_years():
        years, _ = AccountingService.get_fiscal_years()
        return jsonify(years), 200

    @bp.route("/fiscal-years", methods=["POST"])
    @require_permission("accounting.create")
    def create_fiscal_year():
        data = request.get_json(silent=True) or {}
        fy, status = AccountingService.create_fiscal_year(data)
        return jsonify(fy), status

    # -- Accounting Period Routes --
    @bp.route("/accounting-periods", methods=["GET"])
    @require_permission("accounting.read")
    def list_accounting_periods():
        fy_id = request.args.get("fiscal_year_id", type=int)
        periods, _ = AccountingService.get_accounting_periods(fiscal_year_id=fy_id)
        return jsonify(periods), 200

    @bp.route("/accounting-periods", methods=["POST"])
    @require_permission("accounting.create")
    def create_accounting_period():
        data = request.get_json(silent=True) or {}
        period, status = AccountingService.create_accounting_period(data)
        return jsonify(period), status

    @bp.route("/accounting-periods/<int:period_id>/close", methods=["POST"])
    @require_permission("accounting.close_period")
    def close_period(period_id):
        result, status = AccountingService.close_period(period_id)
        return jsonify(result), status

    # -- Journal Routes --
    @bp.route("/journals", methods=["GET"])
    @require_permission("accounting.read")
    def list_journals():
        journal_type = request.args.get("journal_type")
        journals, _ = AccountingService.get_journals(journal_type=journal_type)
        return jsonify(journals), 200

    @bp.route("/journals", methods=["POST"])
    @require_permission("accounting.create")
    def create_journal():
        data = request.get_json(silent=True) or {}
        journal, status = AccountingService.create_journal(data)
        return jsonify(journal), status

    # -- Tax Routes (enum) --
    @bp.route("/taxes", methods=["GET"])
    @require_permission("accounting.read")
    def list_taxes():
        items = [{"code": t.name, "name": t.value} for t in Tax]
        return jsonify({"items": items, "total": len(items), "page": 1, "limit": len(items)}), 200

    @bp.route("/tax-rates", methods=["GET"])
    @require_permission("accounting.read")
    def list_tax_rates():
        rates, _ = AccountingService.get_tax_rates()
        return jsonify(rates), 200

    @bp.route("/tax-rates", methods=["POST"])
    @require_permission("accounting.create")
    def create_tax_rate():
        data = request.get_json(silent=True) or {}
        rate, status = AccountingService.create_tax_rate(data)
        return jsonify(rate), status

    # -- Customer Account Routes --
    @bp.route("/customer-accounts", methods=["GET"])
    @require_permission("accounting.read")
    def list_customer_accounts():
        accounts, _ = AccountingService.get_customer_accounts()
        return jsonify(accounts), 200

    @bp.route("/customer-accounts", methods=["POST"])
    @require_permission("accounting.create")
    def create_customer_account():
        data = CustomerAccountCreateSchema().load(request.get_json(silent=True) or {})
        ca, status = AccountingService.create_customer_account(data)
        return jsonify(ca), status

    # -- Supplier Account Routes --
    @bp.route("/supplier-accounts", methods=["GET"])
    @require_permission("accounting.read")
    def list_supplier_accounts():
        accounts, _ = AccountingService.get_supplier_accounts()
        return jsonify(accounts), 200

    @bp.route("/supplier-accounts", methods=["POST"])
    @require_permission("accounting.create")
    def create_supplier_account():
        data = SupplierAccountCreateSchema().load(request.get_json(silent=True) or {})
        sa, status = AccountingService.create_supplier_account(data)
        return jsonify(sa), status

    # -- Bank Account Routes --
    @bp.route("/bank-accounts", methods=["GET"])
    @require_permission("accounting.read")
    def list_bank_accounts():
        accounts, _ = AccountingService.get_bank_accounts()
        return jsonify(accounts), 200

    @bp.route("/bank-accounts", methods=["POST"])
    @require_permission("accounting.create")
    def create_bank_account():
        data = BankAccountCreateSchema().load(request.get_json(silent=True) or {})
        ba, status = AccountingService.create_bank_account(data)
        return jsonify(ba), status

    # -- Cash Register Routes --
    @bp.route("/cash-registers", methods=["GET"])
    @require_permission("accounting.read")
    def list_cash_registers():
        registers, _ = AccountingService.get_cash_registers()
        return jsonify(registers), 200

    @bp.route("/cash-registers", methods=["POST"])
    @require_permission("accounting.create")
    def create_cash_register():
        data = CashRegisterCreateSchema().load(request.get_json(silent=True) or {})
        cr, status = AccountingService.create_cash_register(data)
        return jsonify(cr), status

    # -- Expense Routes --
    @bp.route("/expenses", methods=["GET"])
    @require_permission("expense.read")
    def list_expenses():
        expenses, _ = AccountingService.get_expenses()
        return jsonify(expenses), 200

    @bp.route("/expenses", methods=["POST"])
    @require_permission("expense.create")
    def create_expense():
        data = ExpenseCreateSchema().load(request.get_json(silent=True) or {})
        expense, status = AccountingService.create_expense(data)
        return jsonify(expense), status

    # -- Expense Category Routes --
    @bp.route("/expense-categories", methods=["GET"])
    @require_permission("expense.read")
    def list_expense_categories():
        categories, _ = AccountingService.get_expense_categories()
        return jsonify(categories), 200

    @bp.route("/expense-categories", methods=["POST"])
    @require_permission("expense.create")
    def create_expense_category():
        data = ExpenseCategoryCreateSchema().load(request.get_json(silent=True) or {})
        cat, status = AccountingService.create_expense_category(data)
        return jsonify(cat), status

    # -- Cost Center Routes --
    @bp.route("/cost-centers", methods=["GET"])
    @require_permission("expense.read")
    def list_cost_centers():
        centers, _ = AccountingService.get_cost_centers()
        return jsonify(centers), 200

    @bp.route("/cost-centers", methods=["POST"])
    @require_permission("expense.create")
    def create_cost_center():
        data = CostCenterCreateSchema().load(request.get_json(silent=True) or {})
        cc, status = AccountingService.create_cost_center(data)
        return jsonify(cc), status

    # -- Journal Entry Routes --
    @bp.route("/journal-entries", methods=["GET"])
    @require_permission("accounting.read")
    def list_journal_entries():
        page = max(1, request.args.get("page", 1, type=int) or 1)
        limit = min(200, max(1, request.args.get("limit", 20, type=int) or 20))
        status = request.args.get("status")
        period_id = request.args.get("period_id", type=int)
        result, code = AccountingService.get_journal_entries(
            page=page, limit=limit, status=status, period_id=period_id,
        )
        return jsonify(result), code

    @bp.route("/journal-entries", methods=["POST"])
    @require_permission("accounting.create")
    def create_journal_entry():
        data = request.get_json(silent=True) or {}
        result, status = AccountingService.create_journal_entry(data)
        return jsonify(result), status

    @bp.route("/journal-entries/<int:entry_id>/post", methods=["POST"])
    @require_permission("accounting.validate")
    def post_journal_entry(entry_id):
        result, status = AccountingService.post_journal_entry(entry_id)
        return jsonify(result), status

    @bp.route("/journal-entries/<int:entry_id>/cancel", methods=["POST"])
    @require_permission("accounting.validate")
    def cancel_journal_entry(entry_id):
        result, status = AccountingService.cancel_journal_entry(entry_id)
        return jsonify(result), status

    @bp.route("/journal-entries/<int:entry_id>/reverse", methods=["POST"])
    @require_permission("accounting.validate")
    def reverse_journal_entry(entry_id):
        result, status = AccountingService.reverse_journal_entry(entry_id)
        return jsonify(result), status

    # -- Reports --
    @bp.route("/trial-balance", methods=["GET"])
    @require_permission("accounting.read")
    def trial_balance():
        fy_id = request.args.get("fiscal_year_id", type=int)
        period_id = request.args.get("period_id", type=int)
        report, _ = AccountingService.get_trial_balance(fiscal_year_id=fy_id, period_id=period_id)
        return jsonify(report), 200

    @bp.route("/general-ledger", methods=["GET"])
    @require_permission("accounting.read")
    def general_ledger():
        account_id = request.args.get("account_id", type=int)
        period_id = request.args.get("period_id", type=int)
        ledger, _ = AccountingService.get_general_ledger(account_id=account_id, period_id=period_id)
        return jsonify(ledger), 200

    @bp.route("/balance-sheet", methods=["GET"])
    @require_permission("accounting.read")
    def balance_sheet():
        fy_id = request.args.get("fiscal_year_id", type=int)
        bs, _ = AccountingService.get_balance_sheet(fiscal_year_id=fy_id)
        return jsonify(bs), 200

    @bp.route("/income-statement", methods=["GET"])
    @require_permission("accounting.read")
    def income_statement():
        fy_id = request.args.get("fiscal_year_id", type=int)
        is_stmt, _ = AccountingService.get_income_statement(fiscal_year_id=fy_id)
        return jsonify(is_stmt), 200

    @bp.route("/entry-from-invoice/<int:invoice_id>", methods=["POST"])
    @require_permission("accounting.create")
    def generate_entry_from_invoice(invoice_id):
        result, status = AccountingService.generate_entry_from_invoice(invoice_id)
        return jsonify(result), status

    @bp.route("/entry-from-expense/<int:expense_id>", methods=["POST"])
    @require_permission("accounting.create")
    def generate_entry_from_expense(expense_id):
        result, status = AccountingService.generate_entry_from_expense(expense_id)
        return jsonify(result), status

    return bp