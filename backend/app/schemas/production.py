from marshmallow import Schema, fields, validate, EXCLUDE


class WorkCenterCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    label = fields.String(required=True, validate=validate.Length(min=1, max=160))
    description = fields.String(required=False, load_default=None, allow_none=True)
    capacity_hours_per_day = fields.Decimal(
        required=False, load_default=8, as_string=True,
        validate=validate.Range(min=0, error="La capacite doit etre positive ou nulle."),
    )
    status = fields.String(required=False, load_default="actif",
                           validate=validate.OneOf(["actif", "inactif", "maintenance"]))


class WorkCenterUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    label = fields.String(required=False, validate=validate.Length(min=1, max=160))
    description = fields.String(required=False, allow_none=True)
    capacity_hours_per_day = fields.Decimal(required=False, as_string=True, validate=validate.Range(min=0))
    status = fields.String(required=False, validate=validate.OneOf(["actif", "inactif", "maintenance"]))


class ProductionOrderCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    product_id = fields.Integer(required=True)
    recipe_id = fields.Integer(required=True)
    qty_prevue = fields.Decimal(
        required=True, as_string=True,
        validate=validate.Range(min=0, error="La quantite prevue doit etre strictement positive."),
    )
    work_center_id = fields.Integer(required=False, load_default=None)
    priority = fields.Integer(required=False, load_default=5, validate=validate.Range(min=1, max=10))
    date_planifiee = fields.Date(required=False, load_default=None)
    operateurs = fields.Integer(required=False, load_default=0, validate=validate.Range(min=0))
    notes = fields.String(required=False, load_default=None, allow_none=True)


class ProductionOrderUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    work_center_id = fields.Integer(required=False, load_default=None)
    priority = fields.Integer(required=False, validate=validate.Range(min=1, max=10))
    date_planifiee = fields.Date(required=False, load_default=None)
    operateurs = fields.Integer(required=False, validate=validate.Range(min=0))
    notes = fields.String(required=False, allow_none=True)


class ConsumptionItemSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    raw_material_id = fields.Integer(required=True)
    qty = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    batch_id = fields.Integer(required=False, load_default=None)
    pertes_qty = fields.Decimal(required=False, load_default=0, as_string=True, validate=validate.Range(min=0))


class ProduceItemSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    product_id = fields.Integer(required=True)
    qty = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    qty_rejetee = fields.Decimal(required=False, load_default=0, as_string=True, validate=validate.Range(min=0))
    batch_id = fields.Integer(required=False, load_default=None)


class ConsumeSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    items = fields.List(
        fields.Nested(ConsumptionItemSchema), required=True,
        validate=validate.Length(min=1, error="Au moins une ligne de consommation est requise."),
    )


class ProduceSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    items = fields.List(
        fields.Nested(ProduceItemSchema), required=True,
        validate=validate.Length(min=1, error="Au moins une ligne de production est requise."),
    )


class LossCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    raw_material_id = fields.Integer(required=False, load_default=None)
    product_id = fields.Integer(required=False, load_default=None)
    type_perte = fields.String(required=False, load_default="autre", validate=validate.Length(max=40))
    qty = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    motif = fields.String(required=False, load_default=None, allow_none=True)
