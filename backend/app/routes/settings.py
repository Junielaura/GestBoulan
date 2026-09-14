from flask import Blueprint, jsonify, request

from app.permissions.rbac import require_permission
from app.utils.audit import audit

bp = Blueprint("settings", __name__, url_prefix="/settings")


@bp.get("")
@require_permission("settings.update")
def get_settings():
    return jsonify({"items": [], "total": 0, "page": 1, "limit": 0}), 200


@bp.put("")
@require_permission("settings.update")
def update_settings():
    data = request.get_json(silent=True) or {}
    audit("update", "settings", "Settings", None,
          new_values=data)
    return jsonify({"message": "Paramètres mis à jour", "data": data}), 200


@bp.get("/users")
@require_permission("user.read")
def list_settings_users():
    return jsonify({"items": [], "total": 0}), 200


@bp.get("/roles")
@require_permission("role.read")
def list_settings_roles():
    return jsonify({"items": [], "total": 0}), 200
