from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.permissions.rbac import require_permission
from app.schemas.traceability import BlockCascadeSchema
from app.services import traceability_service


def _parse_int(name, default, minimum, maximum):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"Parametre {name} invalide.", code="INVALID_QUERY_PARAM")
    if value < minimum or value > maximum:
        raise ValidationError(f"Parametre {name} hors bornes.", code="INVALID_QUERY_PARAM")
    return value


def build_traceability_blueprint():
    bp = Blueprint("traceability", __name__, url_prefix="/traceability")

    @bp.get("/batch/<int:batch_id>/upstream", endpoint="upstream")
    @require_permission("traceability.read")
    def _upstream(batch_id):
        max_depth = _parse_int("max_depth", 50, 1, 1000)
        return jsonify(traceability_service.upstream_trace(batch_id, max_depth=max_depth)), 200

    @bp.get("/batch/<int:batch_id>/downstream", endpoint="downstream")
    @require_permission("traceability.read")
    def _downstream(batch_id):
        max_depth = _parse_int("max_depth", 50, 1, 1000)
        return jsonify(traceability_service.downstream_trace(batch_id, max_depth=max_depth)), 200

    @bp.get("/order/<int:order_id>", endpoint="by_order")
    @require_permission("traceability.read")
    def _by_order(order_id):
        return jsonify(traceability_service.trace_by_order(order_id)), 200

    @bp.get("/batch/<int:batch_id>/block-impact", endpoint="block_impact")
    @require_permission("traceability.read")
    def _block_impact(batch_id):
        result = traceability_service.impact_of_blocked_batch(batch_id, apply=False)
        return jsonify(result), 200

    @bp.post("/batch/<int:batch_id>/block-cascade", endpoint="block_cascade")
    @require_permission("quality.block")
    def _block_cascade(batch_id):
        data = BlockCascadeSchema().load(request.get_json(silent=True) or {})
        result = traceability_service.impact_of_blocked_batch(
            batch_id, apply=True, reason=data["reason"]
        )
        return jsonify(result), 200

    return bp
