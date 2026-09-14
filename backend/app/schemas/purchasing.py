from marshmallow import Schema, fields, validate


class SupplierCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    email = fields.Email(required=False, allow_none=True, load_default=None)
    phone = fields.String(required=False, allow_none=True, load_default=None, validate=validate.Length(max=50))
    address = fields.String(required=False, allow_none=True, load_default=None)


class SupplierUpdateSchema(Schema):
    code = fields.String(required=False, validate=validate.Length(min=1, max=30))
    name = fields.String(required=False, validate=validate.Length(min=1, max=200))
    email = fields.Email(required=False, allow_none=True)
    phone = fields.String(required=False, allow_none=True, validate=validate.Length(max=50))
    address = fields.String(required=False, allow_none=True)
    is_active = fields.Boolean(required=False)
    version = fields.Integer(required=False)


class SupplierContactSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    email = fields.Email(required=False, allow_none=True, load_default=None)
    phone = fields.String(required=False, allow_none=True, load_default=None, validate=validate.Length(max=50))


class PurchaseOrderItemSchema(Schema):
    raw_material_id = fields.Integer(required=True)
    quantity = fields.Decimal(required=True, validate=validate.Range(min=0, error="La quantité doit être positive."))
    unit_price = fields.Decimal(required=True, validate=validate.Range(min=0, error="Le prix unitaire doit être positif."))


class PurchaseOrderItemUpdateSchema(Schema):
    raw_material_id = fields.Integer(required=False)
    quantity = fields.Decimal(required=False, validate=validate.Range(min=0, error="La quantité doit être positive."))
    unit_price = fields.Decimal(required=False, validate=validate.Range(min=0, error="Le prix unitaire doit être positif."))


class PurchaseOrderCreateSchema(Schema):
    supplier_id = fields.Integer(required=True)
    comment = fields.String(required=False, allow_none=True, load_default=None)
    items = fields.List(fields.Nested(PurchaseOrderItemSchema), required=True, validate=validate.Length(min=1, error="Une commande d'achat doit contenir au moins un article."))


class PurchaseOrderUpdateSchema(Schema):
    supplier_id = fields.Integer(required=False)
    comment = fields.String(required=False, allow_none=True)
    items = fields.List(fields.Nested(PurchaseOrderItemUpdateSchema), required=False, validate=validate.Length(min=1, error="Une commande d'achat doit contenir au moins un article."))


class GoodsReceiptItemSchema(Schema):
    purchase_order_item_id = fields.Integer(required=True)
    quantity_received = fields.Decimal(required=True, validate=validate.Range(min=0, error="La quantité reçue doit être positive."))
    condition = fields.String(required=False, load_default="ok", validate=validate.Length(max=50))


class GoodsReceiptCreateSchema(Schema):
    purchase_order_id = fields.Integer(required=True)
    status = fields.String(load_default="pending", validate=validate.OneOf(["pending", "partial", "complete"]))
    delivered_at = fields.DateTime(required=False, allow_none=True, load_default=None)
    comment = fields.String(required=False, allow_none=True, load_default=None)
    items = fields.List(fields.Nested(GoodsReceiptItemSchema), required=True, validate=validate.Length(min=1, error="Une réception doit contenir au moins un article."))