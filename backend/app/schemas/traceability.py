from marshmallow import Schema, fields, validate


class BlockCascadeSchema(Schema):
    reason = fields.String(required=True, validate=validate.Length(min=1, max=500))

    class Meta:
        unknown = "exclude"
