from app.extensions import db
from app.models.security import Permission, Role, User
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS
from app.services.seed_service import ensure_base_data


def test_ensure_base_data_creates_permissions_roles_and_admin(app):
    with app.app_context():
        ensure_base_data()
        assert Permission.query.count() == len(PERMISSION_DEFINITIONS)
        assert Role.query.count() == len(ROLE_DEFAULT_PERMISSIONS)
        admin = User.query.filter_by(username="admin").first()
        assert admin is not None
        assert "ADMINISTRATEUR" in admin.role_codes
        assert admin.has_permission("product.read")


def test_ensure_base_data_is_idempotent(app):
    with app.app_context():
        ensure_base_data()
        ensure_base_data()
        assert Permission.query.count() == len(PERMISSION_DEFINITIONS)
        assert Role.query.count() == len(ROLE_DEFAULT_PERMISSIONS)
        assert User.query.filter_by(username="admin").count() == 1
