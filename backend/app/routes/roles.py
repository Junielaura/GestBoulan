from flask import Blueprint, jsonify, request

from app.errors.exceptions import ConflictError, ValidationError
from app.extensions import db
from app.models.security import Permission, Role
from app.permissions.rbac import require_permission
from app.utils.audit import audit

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


@bp.post("")
@require_permission("role.create")
def create_role():
    data = request.get_json(silent=True) or {}
    if not data.get("code") or not data.get("name"):
        raise ValidationError("Code et name sont requis.", code="MISSING_FIELDS")
    if Role.query.filter_by(code=data["code"]).first():
        raise ConflictError("Role déjà existant.", code="ROLE_EXISTS")
    role = Role(code=data["code"], name=data["name"], description=data.get("description", ""))
    if "permission_codes" in data:
        perms = Permission.query.filter(Permission.code.in_(data["permission_codes"])).all()
        role.permissions = list(perms)
    db.session.add(role)
    db.session.commit()
    audit("create", "roles", "Role", role.id, new_values=data)
    return jsonify(role.to_dict()), 201


@bp.put("/<int:role_id>")
@require_permission("role.update")
def update_role(role_id):
    role = Role.query.get(role_id)
    if not role:
        return jsonify({"error": "Role non trouvé"}), 404
    data = request.get_json(silent=True) or {}
    if "code" in data:
        role.code = data["code"]
    if "name" in data:
        role.name = data["name"]
    if "description" in data:
        role.description = data["description"]
    if "permission_codes" in data:
        perms = Permission.query.filter(Permission.code.in_(data["permission_codes"])).all()
        role.permissions = list(perms)
    db.session.commit()
    audit("update", "roles", "Role", role.id, new_values=data)
    return jsonify(role.to_dict()), 200


@bp.delete("/<int:role_id>")
@require_permission("role.delete")
def delete_role(role_id):
    role = Role.query.get(role_id)
    if not role:
        return jsonify({"error": "Role non trouvé"}), 404
    db.session.delete(role)
    db.session.commit()
    audit("delete", "roles", "Role", role.id)
    return jsonify({"message": "Role supprimé"}), 200
