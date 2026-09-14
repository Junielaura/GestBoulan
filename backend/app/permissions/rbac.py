from functools import wraps

from flask_jwt_extended import get_jwt_identity, jwt_required

from app.errors.exceptions import ForbiddenError, UnauthorizedError
from app.extensions import db
from app.models.security import User
from app.utils.audit import audit


def get_current_user():
    identity = get_jwt_identity()
    if not identity:
        raise UnauthorizedError("Authentification requise.", code="UNAUTHENTICATED")
    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        raise UnauthorizedError("Identité invalide.", code="INVALID_IDENTITY")
    user = db.session.get(User, user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("Compte inactif ou introuvable.", code="ACCOUNT_DISABLED")
    return user


def require_permission(permission_code):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user.has_permission(permission_code):
                audit("403", "rbac", "Permission", None,
                      old_values={"required": permission_code},
                      user_id=user.id, result="DENIED")
                raise ForbiddenError(
                    f"Permission requise : {permission_code}", code="PERMISSION_DENIED"
                )
            return fn(*args, **kwargs)
        return wrapper
    return decorator
