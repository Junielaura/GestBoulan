from marshmallow import Schema, fields, validate


class UnitCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    label = fields.String(required=True, validate=validate.Length(min=1, max=80))


class UnitUpdateSchema(Schema):
    code = fields.String(required=False, validate=validate.Length(min=1, max=20))
    label = fields.String(required=False, validate=validate.Length(min=1, max=80))


class ProductCategoryCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    label = fields.String(required=True, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True, load_default=None)


class ProductCategoryUpdateSchema(Schema):
    code = fields.String(required=False, validate=validate.Length(min=1, max=30))
    label = fields.String(required=False, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True)


class RawMaterialCategoryCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    label = fields.String(required=True, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True, load_default=None)


class RawMaterialCategoryUpdateSchema(Schema):
    code = fields.String(required=False, validate=validate.Length(min=1, max=30))
    label = fields.String(required=False, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True)


class ProductCreateSchema(Schema):
    reference = fields.String(required=True, validate=validate.Length(min=1, max=40))
    label = fields.String(required=True, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True)
    unit_id = fields.Integer(required=True)
    sale_price = fields.Decimal(required=True, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True, load_default=None)
    stock_min = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))


class ProductUpdateSchema(Schema):
    reference = fields.String(required=False, validate=validate.Length(min=1, max=40))
    label = fields.String(required=False, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True)
    unit_id = fields.Integer(required=False)
    sale_price = fields.Decimal(required=False, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True)
    stock_min = fields.Decimal(required=False, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, validate=validate.Range(min=0))


class RawMaterialCreateSchema(Schema):
    reference = fields.String(required=True, validate=validate.Length(min=1, max=40))
    label = fields.String(required=True, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True)
    unit_id = fields.Integer(required=True)
    purchase_price = fields.Decimal(required=True, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True, load_default=None)
    stock_min = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))


class RawMaterialUpdateSchema(Schema):
    reference = fields.String(required=False, validate=validate.Length(min=1, max=40))
    label = fields.String(required=False, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True)
    unit_id = fields.Integer(required=False)
    purchase_price = fields.Decimal(required=False, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True)
    stock_min = fields.Decimal(required=False, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, validate=validate.Range(min=0))