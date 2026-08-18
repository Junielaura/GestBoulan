from flask import Blueprint, jsonify, request

from app.models.audit import AuditLog
from app.permissions.rbac import require_permission

bp = Blueprint("audit", __name__, url_prefix="/audit")


@bp.get("")
@require_permission("audit.read")
def list_audit():
    """Logs d'audit, filtrables par module/entité/id. Tri chronologique décroissant."""
    module = request.args.get("module")
    entity = request.args.get("entity")
    entity_id = request.args.get("entity_id")
    page = _parse_int("page", 1, 1, 1_000_000)
    limit = _parse_int("limit", 50, 1, 200)

    query = AuditLog.query
    if module:
        query = query.filter(AuditLog.module == module)
    if entity:
        query = query.filter(AuditLog.entity == entity)
    if entity_id:
        query = query.filter(AuditLog.entity_id == entity_id)

    total = query.count()
    logs = (
        query.order_by(AuditLog.timestamp.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return jsonify(
        {
            "items": [log.to_dict() for log in logs],
            "total": total,
            "page": page,
            "limit": limit,
        }
    ), 200


def _parse_int(name, default, minimum, maximum):
    try:
        value = int(request.args.get(name, default))
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(maximum, value))
