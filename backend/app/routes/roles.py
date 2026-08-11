from flask import Blueprint, jsonify

from app.models.security import Permission, Role
from app.permissions.rbac import require_permission

bp = Blueprint("roles", __name__, url_prefix="/roles")


@bp.get("")
@require_permission("role.read")
def list_roles():
    roles = Role.query.order_by(Role.id).all()
    return jsonify([r.to_dict() for r in roles]), 200


@bp.get("/permissions")
@require_permission("role.read")
def list_permissions():
    permissions = Permission.query.order_by(Permission.code).all()
    return jsonify([p.to_dict() for p in permissions]), 200
