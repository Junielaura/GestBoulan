from marshmallow import Schema, fields, validate, EXCLUDE


class RecipeIngredientCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    raw_material_id = fields.Integer(required=True)
    quantity = fields.Decimal(
        required=True, as_string=True,
        validate=validate.Range(min=0, error="La quantité doit être strictement positive."),
    )
    loss_pct = fields.Decimal(
        required=False, load_default=0, as_string=True,
        validate=validate.Range(min=0, error="Les pertes théoriques doivent être positives ou nulles."),
    )


class RecipeIngredientUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    raw_material_id = fields.Integer(required=False)
    quantity = fields.Decimal(
        required=False, as_string=True,
        validate=validate.Range(min=0, error="La quantité doit être strictement positive."),
    )
    loss_pct = fields.Decimal(
        required=False, as_string=True,
        validate=validate.Range(min=0, error="Les pertes théoriques doivent être positives ou nulles."),
    )


class RecipeCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    product_id = fields.Integer(required=True)
    label = fields.String(required=False, load_default=None, allow_none=True, validate=validate.Length(max=160))
    yield_qty = fields.Decimal(
        required=True, as_string=True,
        validate=validate.Range(min=0, error="Le rendement doit être strictement positif."),
    )
    prep_minutes = fields.Integer(
        required=False, load_default=None, validate=validate.Range(min=0, error="La durée de préparation doit être positive."),
    )
    cook_minutes = fields.Integer(
        required=False, load_default=None, validate=validate.Range(min=0, error="La durée de cuisson doit être positive."),
    )
    temperature_c = fields.Decimal(
        required=False, load_default=None, as_string=True,
        validate=validate.Range(min=0, error="La température doit être positive."),
    )
    instructions = fields.String(required=False, load_default=None, allow_none=True)
    ingredients = fields.List(
        fields.Nested(RecipeIngredientCreateSchema),
        required=True,
        validate=validate.Length(min=1, error="Une recette doit contenir au moins un ingrédient."),
    )


class RecipeUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    product_id = fields.Integer(required=False)
    label = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    yield_qty = fields.Decimal(
        required=False, as_string=True,
        validate=validate.Range(min=0, error="Le rendement doit être strictement positif."),
    )
    prep_minutes = fields.Integer(required=False, allow_none=True, validate=validate.Range(min=0))
    cook_minutes = fields.Integer(required=False, allow_none=True, validate=validate.Range(min=0))
    temperature_c = fields.Decimal(required=False, allow_none=True, as_string=True, validate=validate.Range(min=0))
    instructions = fields.String(required=False, allow_none=True)
    ingredients = fields.List(
        fields.Nested(RecipeIngredientUpdateSchema),
        required=False,
        validate=validate.Length(min=1, error="Une recette doit contenir au moins un ingrédient."),
    )


class RecipeVersionCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    version = fields.String(required=False, load_default=None, validate=validate.Length(max=20))
    yield_qty = fields.Decimal(required=False, as_string=True, validate=validate.Range(min=0))
    prep_minutes = fields.Integer(required=False, allow_none=True, validate=validate.Range(min=0))
    cook_minutes = fields.Integer(required=False, allow_none=True, validate=validate.Range(min=0))
    temperature_c = fields.Decimal(required=False, allow_none=True, as_string=True, validate=validate.Range(min=0))
    instructions = fields.String(required=False, allow_none=True)
    ingredients = fields.List(
        fields.Nested(RecipeIngredientCreateSchema),
        required=False,
        validate=validate.Length(min=1, error="Une recette doit contenir au moins un ingrédient."),
    )


class TargetQuantitySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    target_qty = fields.Decimal(
        required=True, as_string=True,
        validate=validate.Range(min=0, error="La quantité cible doit être strictement positive."),
    )
