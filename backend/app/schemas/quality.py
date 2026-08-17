from marshmallow import Schema, fields, validate, EXCLUDE

from app.models.quality import (
    QualityControlStatus,
    QualityCriterionCategory,
    QualityCriterionType,
    QualityResultStatus,
    QualityTargetType,
)


_TARGET_TYPE_VALUES = [t.value for t in QualityTargetType]
_CATEGORY_VALUES = [c.value for c in QualityCriterionCategory]
_CRITERION_TYPE_VALUES = [c.value for c in QualityCriterionType]
_RESULT_VALUES = [r.value for r in QualityResultStatus]
_STATUS_VALUES = [s.value for s in QualityControlStatus]


class QualityCriterionCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    code = fields.String(required=True, validate=validate.Length(min=1, max=40))
    label = fields.String(required=True, validate=validate.Length(min=1, max=120))
    target_type = fields.String(required=True, validate=validate.OneOf(_TARGET_TYPE_VALUES))
    category = fields.String(required=True, validate=validate.OneOf(_CATEGORY_VALUES))
    criterion_type = fields.String(required=True, validate=validate.OneOf(_CRITERION_TYPE_VALUES))
    value_min = fields.Decimal(required=False, load_default=None, allow_none=True, as_string=True)
    value_max = fields.Decimal(required=False, load_default=None, allow_none=True, as_string=True)
    unit = fields.String(required=False, load_default=None, allow_none=True, validate=validate.Length(max=20))
    is_active = fields.Boolean(required=False, load_default=True)


class QualityCriterionUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    label = fields.String(required=False, validate=validate.Length(min=1, max=120))
    category = fields.String(required=False, validate=validate.OneOf(_CATEGORY_VALUES))
    criterion_type = fields.String(required=False, validate=validate.OneOf(_CRITERION_TYPE_VALUES))
    value_min = fields.Decimal(required=False, allow_none=True, as_string=True)
    value_max = fields.Decimal(required=False, allow_none=True, as_string=True)
    unit = fields.String(required=False, allow_none=True, validate=validate.Length(max=20))
    is_active = fields.Boolean(required=False)


class QualityControlCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    target_type = fields.String(required=True, validate=validate.OneOf(_TARGET_TYPE_VALUES))
    batch_id = fields.Integer(required=False, load_default=None, allow_none=True)
    order_id = fields.Integer(required=False, load_default=None, allow_none=True)
    criterion_ids = fields.List(
        fields.Integer(), required=True,
        validate=validate.Length(min=1, error="Au moins un critere est requis."),
    )

    def validate_target_xor(self, data, **_):
        batch_id = data.get("batch_id")
        order_id = data.get("order_id")
        if (batch_id is None and order_id is None) or (batch_id is not None and order_id is not None):
            from app.errors.exceptions import ValidationError
            raise ValidationError(
                "Un controle cible soit un lot, soit un OF (XOR).",
                code="CONTROL_TARGET_REQUIRED",
            )


class QualityResultCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    criterion_id = fields.Integer(required=True)
    result = fields.String(required=True, validate=validate.OneOf(_RESULT_VALUES))
    value = fields.String(required=False, load_default=None, allow_none=True, validate=validate.Length(max=80))
    notes = fields.String(required=False, load_default=None, allow_none=True, validate=validate.Length(max=255))


class QualityControlStatusUpdateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(required=True, validate=validate.OneOf(_STATUS_VALUES))
