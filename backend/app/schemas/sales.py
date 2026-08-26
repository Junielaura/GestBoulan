from marshmallow import Schema, fields, validate, EXCLUDE


# -- Customer Schemas --
class CustomerCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    customer_type = fields.String(
        required=False,
        validate=validate.OneOf([
            "particulier", "grossiste", "restaurant", "supermarche",
            "hotel", "boutique", "distributeur", "entreprise",
        ]),
    )
    phone = fields.String(required=False, validate=validate.Length(max=50))
    email = fields.String(required=False, validate=validate.Length(max=255))
    address = fields.String(required=False, validate=validate.Length(max=500))
    city = fields.String(required=False, validate=validate.Length(max=100))
    payment_terms = fields.String(required=False, validate=validate.Length(max=50))
    credit_limit = fields.Decimal(required=False, as_string=True)
    status = fields.String(required=False, validate=validate.OneOf(["actif", "inactif", "suspendu"]))


class CustomerUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False, validate=validate.Length(min=1, max=200))
    customer_type = fields.String(
        required=False,
        validate=validate.OneOf([
            "particulier", "grossiste", "restaurant", "supermarche",
            "hotel", "boutique", "distributeur", "entreprise",
        ]),
    )
    phone = fields.String(required=False, validate=validate.Length(max=50))
    email = fields.String(required=False, validate=validate.Length(max=255))
    address = fields.String(required=False, validate=validate.Length(max=500))
    city = fields.String(required=False, validate=validate.Length(max=100))
    payment_terms = fields.String(required=False, validate=validate.Length(max=50))
    credit_limit = fields.Decimal(required=False, as_string=True)
    status = fields.String(required=False, validate=validate.OneOf(["actif", "inactif", "suspendu"]))
    version = fields.Integer(required=False)


class CustomerReactivateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(required=True, validate=validate.OneOf(["actif", "inactif"]))


# -- Sales Order Schemas --
class SalesOrderItemSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    product_id = fields.Integer(required=True)
    quantity = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    unit_price = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    discount_percent = fields.Decimal(required=False, as_string=True, load_default=0, validate=validate.Range(min=0, max=100))


class SalesOrderCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    reference = fields.String(required=False, validate=validate.Length(min=1, max=40))
    customer_id = fields.Integer(required=True)
    status = fields.String(required=False)
    notes = fields.String(required=False)
    items = fields.Nested("SalesOrderItemSchema", many=True, required=False)


class SalesOrderUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(required=False)
    notes = fields.String(required=False)
    items = fields.Nested("SalesOrderItemSchema", many=True, required=False)


# -- Delivery Schemas --
class DeliveryItemSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    sales_order_item_id = fields.Integer(required=True)
    quantity = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    quantity_delivered = fields.Decimal(required=False, as_string=True, load_default=0, validate=validate.Range(min=0))
    lot_reference = fields.String(required=False, validate=validate.Length(max=80))
    condition = fields.String(required=False, validate=validate.OneOf(["ok", "abime", "retourne"]))


class DeliveryCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    reference = fields.String(required=False, validate=validate.Length(min=1, max=40))
    customer_id = fields.Integer(required=True)
    sales_order_id = fields.Integer(required=False)
    status = fields.String(required=False)
    driver_name = fields.String(required=False, validate=validate.Length(max=100))
    vehicle_id = fields.String(required=False, validate=validate.Length(max=50))
    delivery_date = fields.DateTime(required=False)
    address = fields.String(required=False, validate=validate.Length(max=500))
    notes = fields.String(required=False)
    items = fields.Nested("DeliveryItemSchema", many=True, required=False)


class DeliveryUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(required=False)
    driver_name = fields.String(required=False, validate=validate.Length(max=100))
    vehicle_id = fields.String(required=False, validate=validate.Length(max=50))
    delivery_date = fields.DateTime(required=False)
    address = fields.String(required=False, validate=validate.Length(max=500))
    notes = fields.String(required=False)