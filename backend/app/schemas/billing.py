from marshmallow import Schema, fields, validate, EXCLUDE


# -- Invoice Schemas --
class InvoiceItemSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    description = fields.String(required=True, validate=validate.Length(min=1, max=200))
    quantity = fields.Decimal(required=True, as_string=True)
    unit_price = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    discount_percent = fields.Decimal(required=False, as_string=True, load_default=0, validate=validate.Range(min=0, max=100))
    unit_total = fields.Decimal(required=False, as_string=True)


class InvoiceCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    invoice_type = fields.String(required=True, validate=validate.OneOf(["client", "fournisseur"]))
    customer_id = fields.Integer(required=False)
    supplier_id = fields.Integer(required=False)
    status = fields.String(required=False)
    issue_date = fields.DateTime(required=False)
    due_date = fields.DateTime(required=False)
    discount_amount = fields.Decimal(required=False, as_string=True)
    notes = fields.String(required=False)
    items = fields.Nested("InvoiceItemSchema", many=True, required=True)


class InvoiceIssueSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    payment_method_id = fields.Integer(required=True)


class InvoiceUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(required=False)
    discount_amount = fields.Decimal(required=False, as_string=True)
    notes = fields.String(required=False)


class InvoiceSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    reference = fields.String(dump_only=True)
    invoice_type = fields.String(dump_only=True)
    status = fields.String(dump_only=True)
    subtotal = fields.Decimal(dump_only=True, as_string=True)
    tax_amount = fields.Decimal(dump_only=True, as_string=True)
    total_amount = fields.Decimal(dump_only=True, as_string=True)
    items = fields.Nested("InvoiceItemSchema", many=True, dump_only=True)


# -- Payment Method Schemas --
class PaymentMethodSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    label = fields.String(required=True, validate=validate.Length(min=1, max=100))
    is_active = fields.Boolean(required=False, load_default=True)


class PaymentMethodCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    label = fields.String(required=True, validate=validate.Length(min=1, max=100))
    is_active = fields.Boolean(required=False, load_default=True)


# -- Payment Schemas --
class PaymentSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    reference = fields.String(dump_only=True)
    invoice_id = fields.Integer(dump_only=True)
    payment_method_id = fields.Integer(dump_only=True)
    amount = fields.Decimal(dump_only=True, as_string=True)
    payment_date = fields.DateTime(dump_only=True)
    transaction_id = fields.String(dump_only=True)
    notes = fields.String(dump_only=True)


class PaymentCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    invoice_id = fields.Integer(required=False)
    payment_method_id = fields.Integer(required=True)
    amount = fields.Decimal(required=True, as_string=True)
    transaction_id = fields.String(required=False, validate=validate.Length(max=100))
    notes = fields.String(required=False)


# -- Credit Note Schemas --
class CreditNoteSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    reference = fields.String(dump_only=True)
    invoice_id = fields.Integer(dump_only=True)
    type = fields.String(dump_only=True)
    amount = fields.Decimal(dump_only=True, as_string=True)
    issue_date = fields.DateTime(dump_only=True)
    reason = fields.String(dump_only=True)
    used_by_payment_id = fields.Integer(dump_only=True)


class CreditNoteCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    invoice_id = fields.Integer(required=True)
    amount = fields.Decimal(required=True, as_string=True)
    reason = fields.String(required=False, validate=validate.Length(max=255))


class CreditNoteUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    amount = fields.Decimal(required=False, as_string=True)
    reason = fields.String(required=False)


class LettrageCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    payment_id = fields.Integer(required=True)
    invoice_id = fields.Integer(required=True)
    amount = fields.Decimal(required=True, as_string=True)
    reference = fields.String(required=False, validate=validate.Length(max=40))