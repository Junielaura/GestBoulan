from marshmallow import Schema, fields, validate, validates, ValidationError


class LoginSchema(Schema):
    identifier = fields.String(required=True, validate=validate.Length(min=1, max=255))
    password = fields.String(required=True, validate=validate.Length(min=1, max=128))


class ChangePasswordSchema(Schema):
    current_password = fields.String(required=True)
    new_password = fields.String(
        required=True,
        validate=[
            validate.Length(min=8, max=128),
            validate.Regexp(r"(?=.*[a-z])(?=.*[A-Z])(?=.*\d).*", error="Le mot de passe doit contenir minuscule, majuscule et chiffre."),
        ],
    )


class UserCreateSchema(Schema):
    username = fields.String(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    full_name = fields.String(required=False, allow_none=True, load_default="")
    role_codes = fields.List(fields.String(), required=False, load_default=[])


class UserUpdateSchema(Schema):
    email = fields.Email(required=False)
    full_name = fields.String(required=False, allow_none=True)
    role_codes = fields.List(fields.String(), required=False, load_default=[])
