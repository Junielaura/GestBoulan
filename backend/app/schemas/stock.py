from marshmallow import Schema, fields, validate


class LocationCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    label = fields.String(required=True, validate=validate.Length(min=1, max=120))
    site = fields.String(required=False, load_default="Usine principale", validate=validate.Length(max=120))
    warehouse = fields.String(required=False, allow_none=True, load_default=None)
    zone = fields.String(required=False, allow_none=True, load_default=None)
    is_default = fields.Boolean(required=False, load_default=False)


class BatchCreateSchema(Schema):
    material_id = fields.Integer(required=True)
    location_id = fields.Integer(required=True)
    expiry_date = fields.DateTime(required=False, allow_none=True)
    external_reference = fields.String(required=False, allow_none=True, load_default=None)
    supplier_id = fields.Integer(required=False, allow_none=True)


class AdjustmentLineSchema(Schema):
    batch_id = fields.Integer(required=True)
    direction = fields.String(required=True, validate=validate.OneOf(["in", "out"]))
    quantity = fields.Decimal(required=True, validate=validate.Range(min=0))
    unit_cost = fields.Decimal(required=False, allow_none=True)


class AdjustmentCreateSchema(Schema):
    reason = fields.String(required=True, validate=validate.Length(min=1))
    lines = fields.List(fields.Nested(AdjustmentLineSchema), required=True, validate=validate.Length(min=1))


class InventoryLineCountSchema(Schema):
    batch_id = fields.Integer(required=True)
    counted_quantity = fields.Decimal(required=True, validate=validate.Range(min=0))


class InventoryCreateSchema(Schema):
    location_id = fields.Integer(required=True)


class InventoryCompleteSchema(Schema):
    lines = fields.List(fields.Nested(InventoryLineCountSchema), required=True)