from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.permissions.rbac import get_current_user, require_permission
from app.services.user_service import UserService
from app.utils.audit import audit

bp = Blueprint("users", __name__, url_prefix="/users")


def _parse_int(name, default, minimum, maximum):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"Paramètre {name} invalide.", code="INVALID_QUERY_PARAM")
    if value < minimum or value > maximum:
        raise ValidationError(f"Paramètre {name} hors bornes.", code="INVALID_QUERY_PARAM")
    return value


@bp.get("")
@require_permission("user.read")
def list_users():
    page = _parse_int("page", 1, 1, 1_000_000)
    limit = _parse_int("limit", 20, 1, 100)
    search = request.args.get("search")
    return jsonify(UserService.list_users(page, limit, search)), 200


@bp.post("")
@require_permission("user.create")
def create_user():
    data = request.get_json(silent=True) or {}
    user = UserService.create_user(data)
    return jsonify(user.to_dict()), 201


@bp.get("/<int:user_id>")
@require_permission("user.read")
def get_user(user_id):
    user = UserService._get_or_404(user_id)
    return jsonify(user.to_dict()), 200


@bp.put("/<int:user_id>")
@require_permission("user.update")
def update_user(user_id):
    user = UserService.update_user(user_id, request.get_json(silent=True) or {})
    return jsonify(user.to_dict()), 200


@bp.post("/<int:user_id>/roles")
@require_permission("user.update")
def assign_roles(user_id):
    data = request.get_json(silent=True) or {}
    if "role_codes" not in data:
        raise ValidationError("Le champ role_codes est requis.", code="MISSING_ROLE_CODES")
    user = UserService.update_user(user_id, {"role_codes": data["role_codes"]})
    return jsonify(user.to_dict()), 200


@bp.post("/<int:user_id>/deactivate")
@require_permission("user.deactivate")
def deactivate(user_id):
    user = UserService.set_active(user_id, False)
    return jsonify(user.to_dict()), 200


@bp.post("/<int:user_id>/activate")
@require_permission("user.deactivate")
def activate(user_id):
    user = UserService.set_active(user_id, True)
    return jsonify(user.to_dict()), 200
