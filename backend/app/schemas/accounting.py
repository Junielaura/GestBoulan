from marshmallow import Schema, fields, validate, EXCLUDE


# -- AccountType Schema --
class AccountTypeSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)


# -- Account Schemas --
class AccountSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    account_type = fields.String(required=True, validate=validate.OneOf([
        "ACTIF", "DETTE", "CAPITAL", "REVENUS", "DEPENSE",
    ]))
    description = fields.String(required=False, validate=validate.Length(max=500))
    is_active = fields.Boolean(required=False, load_default=True)
    deactivated_at = fields.DateTime(dump_only=True)


class AccountCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    account_type = fields.String(required=True, validate=validate.OneOf([
        "ACTIF", "DETTE", "CAPITAL", "REVENUS", "DEPENSE",
    ]))
    description = fields.String(required=False, validate=validate.Length(max=500))
    is_active = fields.Boolean(required=False, load_default=True)


class AccountUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False, validate=validate.Length(min=1, max=120))
    account_type = fields.String(required=False, validate=validate.OneOf([
        "ACTIF", "DETTE", "CAPITAL", "REVENUS", "DEPENSE",
    ]))
    description = fields.String(required=False, validate=validate.Length(max=500))
    is_active = fields.Boolean(required=False)


# -- FiscalYear Schemas --
class FiscalYearSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    start_date = fields.DateTime(dump_only=True)
    end_date = fields.DateTime(dump_only=True)
    status = fields.String(dump_only=True)
    is_closed = fields.Boolean(dump_only=True)


class FiscalYearCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    start_date = fields.DateTime(required=True)
    end_date = fields.DateTime(required=True)
    status = fields.String(required=False, validate=validate.OneOf(["ouverte", "cloturee"]))


class FiscalYearUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    start_date = fields.DateTime(required=False)
    end_date = fields.DateTime(required=False)
    status = fields.String(required=False, validate=validate.OneOf(["ouverte", "cloturee"]))


# -- AccountingPeriod Schemas --
class AccountingPeriodSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    fiscal_year_id = fields.Integer(dump_only=True)
    number = fields.Integer(dump_only=True)
    start_date = fields.DateTime(dump_only=True)
    end_date = fields.DateTime(dump_only=True)
    status = fields.String(dump_only=True)
    is_closed = fields.Boolean(dump_only=True)


class AccountingPeriodCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    fiscal_year_id = fields.Integer(required=True)
    number = fields.Integer(required=True)
    start_date = fields.DateTime(required=True)
    end_date = fields.DateTime(required=True)
    status = fields.String(required=False, validate=validate.OneOf(["ouverte", "cloturee"]))


class AccountingPeriodUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    start_date = fields.DateTime(required=False)
    end_date = fields.DateTime(required=False)
    status = fields.String(required=False, validate=validate.OneOf(["ouverte", "cloturee"]))


# -- Journal Schemas --
class JournalSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    journal_type = fields.String(dump_only=True)
    is_active = fields.Boolean(dump_only=True)


class JournalCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    journal_type = fields.String(required=True, validate=validate.OneOf(["GENERAL", "ACHAT", "VENTE", "BANQUE", "CAISSE"]))
    is_active = fields.Boolean(required=False, load_default=True)


class JournalUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    journal_type = fields.String(required=False, validate=validate.OneOf(["GENERAL", "ACHAT", "VENTE", "BANQUE", "CAISSE"]))
    is_active = fields.Boolean(required=False)


# -- Tax Schemas --
class TaxSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)


class TaxRateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    rate = fields.Decimal(dump_only=True, as_string=True)
    tax_type = fields.String(dump_only=True)
    is_active = fields.Boolean(dump_only=True)


class TaxRateCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=True, validate=validate.Length(min=1, max=50))
    rate = fields.Decimal(required=True, as_string=True)
    tax_type = fields.String(required=True, validate=validate.OneOf(["TVA 0%", "TVA 5%", "TVA 10%", "TVA 20%"]))
    is_active = fields.Boolean(required=False, load_default=True)


class TaxRateUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    rate = fields.Decimal(required=False, as_string=True)
    tax_type = fields.String(required=False, validate=validate.OneOf(["TVA 0%", "TVA 5%", "TVA 10%", "TVA 20%"]))
    is_active = fields.Boolean(required=False)


# -- CustomerAccount Schemas --
class CustomerAccountSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    customer_id = fields.Integer(dump_only=True)
    account_id = fields.Integer(dump_only=True)
    is_primary = fields.Boolean(dump_only=True)


class CustomerAccountCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    customer_id = fields.Integer(required=True)
    account_id = fields.Integer(required=True)
    is_primary = fields.Boolean(required=False, load_default=True)


# -- SupplierAccount Schemas --
class SupplierAccountSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    supplier_id = fields.Integer(dump_only=True)
    account_id = fields.Integer(dump_only=True)
    is_primary = fields.Boolean(dump_only=True)


class SupplierAccountCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    supplier_id = fields.Integer(required=True)
    account_id = fields.Integer(required=True)
    is_primary = fields.Boolean(required=False, load_default=True)


# -- BankAccount Schemas --
class BankAccountSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    account_number = fields.String(dump_only=True)
    bank_name = fields.String(dump_only=True)
    initial_balance = fields.Decimal(dump_only=True, as_string=True)
    current_balance = fields.Decimal(dump_only=True, as_string=True)
    is_active = fields.Boolean(dump_only=True)


class BankAccountCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    account_number = fields.String(required=True, validate=validate.Length(max=50))
    bank_name = fields.String(required=True, validate=validate.Length(max=120))
    initial_balance = fields.Decimal(required=True, as_string=True)
    is_active = fields.Boolean(required=False, load_default=True)


class BankAccountUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False, validate=validate.Length(max=120))
    account_number = fields.String(required=False, validate=validate.Length(max=50))
    bank_name = fields.String(required=False, validate=validate.Length(max=120))
    initial_balance = fields.Decimal(required=False, as_string=True)
    is_active = fields.Boolean(required=False)


# -- CashRegister Schemas --
class CashRegisterSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    initial_balance = fields.Decimal(dump_only=True, as_string=True)
    current_balance = fields.Decimal(dump_only=True, as_string=True)
    is_active = fields.Boolean(dump_only=True)


class CashRegisterCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    initial_balance = fields.Decimal(required=True, as_string=True)
    is_active = fields.Boolean(required=False, load_default=True)


class CashRegisterUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False, validate=validate.Length(max=120))
    initial_balance = fields.Decimal(required=False, as_string=True)
    is_active = fields.Boolean(required=False)


# -- Expense Schemas --
class ExpenseSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    category_id = fields.Integer(dump_only=True)
    amount = fields.Decimal(dump_only=True, as_string=True)
    date = fields.DateTime(dump_only=True)
    is_validated = fields.Boolean(dump_only=True)


class ExpenseCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    category_id = fields.Integer(required=False)
    amount = fields.Decimal(required=True, as_string=True)
    date = fields.DateTime(required=True)
    description = fields.String(required=False)
    is_validated = fields.Boolean(required=False, load_default=False)


class ExpenseUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    category_id = fields.Integer(required=False)
    amount = fields.Decimal(required=False, as_string=True)
    is_validated = fields.Boolean(required=False)


# -- ExpenseCategory Schemas --
class ExpenseCategorySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    is_active = fields.Boolean(dump_only=True)


class ExpenseCategoryCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    is_active = fields.Boolean(required=False, load_default=True)


class ExpenseCategoryUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    is_active = fields.Boolean(required=False)


# -- CostCenter Schemas --
class CostCenterSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    description = fields.String(dump_only=True)
    is_active = fields.Boolean(dump_only=True)


class CostCenterCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False)
    is_active = fields.Boolean(required=False, load_default=True)


class CostCenterUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    description = fields.String(required=False)
    is_active = fields.Boolean(required=False)