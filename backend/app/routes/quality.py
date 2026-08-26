from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.permissions.rbac import require_permission
from app.schemas.quality import (
    QualityControlCreateSchema,
    QualityCriterionCreateSchema, QualityCriterionUpdateSchema,
    QualityResultCreateSchema,
)
from app.services import quality_service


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


def _page_params(limit_default=20):
    page = _parse_int("page", 1, 1, 1_000_000)
    limit = _parse_int("limit", limit_default, 1, 100)
    return page, limit


def build_quality_blueprint():
    bp = Blueprint("quality", __name__, url_prefix="/quality")

    # Criteres
    @bp.get("/criteria", endpoint="list_criteria")
    @require_permission("quality.criterion.read")
    def _list_criteria():
        target_type = request.args.get("target_type")
        is_active_raw = request.args.get("is_active")
        is_active = None
        if is_active_raw is not None:
            is_active = is_active_raw.lower() in ("1", "true", "yes")
        items = quality_service.list_criteria(target_type=target_type, is_active=is_active)
        return jsonify({"items": items}), 200

    @bp.post("/criteria", endpoint="create_criterion")
    @require_permission("quality.criterion.create")
    def _create_criterion():
        data = QualityCriterionCreateSchema().load(request.get_json(silent=True) or {})
        crit = quality_service.create_criterion(data)
        return jsonify(crit.to_dict()), 201

    @bp.get("/criteria/<int:criterion_id>", endpoint="get_criterion")
    @require_permission("quality.criterion.read")
    def _get_criterion(criterion_id):
        from app.services.quality_service import _get_criterion_or_404
        return jsonify(_get_criterion_or_404(criterion_id).to_dict()), 200

    @bp.put("/criteria/<int:criterion_id>", endpoint="update_criterion")
    @require_permission("quality.criterion.update")
    def _update_criterion(criterion_id):
        data = QualityCriterionUpdateSchema().load(request.get_json(silent=True) or {})
        crit = quality_service.update_criterion(criterion_id, data)
        return jsonify(crit.to_dict()), 200

    # Controles
    @bp.get("/controls", endpoint="list_controls")
    @require_permission("quality.control.read")
    def _list_controls():
        page, limit = _page_params()
        target_type = request.args.get("target_type")
        batch_id = _parse_int("batch_id", None, 1, 10**9)
        order_id = _parse_int("order_id", None, 1, 10**9)
        status = request.args.get("status")
        result = quality_service.list_controls(
            target_type=target_type, batch_id=batch_id, order_id=order_id,
            status=status, page=page, limit=limit,
        )
        return jsonify(result), 200

    @bp.post("/controls", endpoint="create_control")
    @require_permission("quality.control.create")
    def _create_control():
        schema = QualityControlCreateSchema()
        data = schema.load(request.get_json(silent=True) or {})
        schema.validate_target_xor(data)
        ctl = quality_service.create_control(data)
        return jsonify(ctl.to_dict()), 201

    @bp.get("/controls/<int:control_id>", endpoint="get_control")
    @require_permission("quality.control.read")
    def _get_control(control_id):
        ctl = quality_service.get_control(control_id)
        return jsonify(ctl.to_dict()), 200

    @bp.post("/controls/<int:control_id>/results", endpoint="record_result")
    @require_permission("quality.control.create")
    def _record_result(control_id):
        data = QualityResultCreateSchema().load(request.get_json(silent=True) or {})
        ctl = quality_service.record_result(control_id, data)
        return jsonify(ctl.to_dict()), 200

    @bp.post("/controls/<int:control_id>/finalize", endpoint="finalize_control")
    @require_permission("quality.control.finalize")
    def _finalize_control(control_id):
        ctl = quality_service.finalize_control(control_id)
        return jsonify(ctl.to_dict()), 200

    @bp.put("/controls/<int:control_id>/status", endpoint="update_status")
    @require_permission("quality.update")
    def _update_status(control_id):
        body = request.get_json(silent=True) or {}
        status_raw = body.get("status")
        from app.models.quality import QualityResultStatus
        try:
            decision = QualityResultStatus(status_raw)
        except ValueError:
            return jsonify({
                "error": "Decision invalide. Les decisions valides sont CONFORME, "
                         "NON_CONFORME, PARTIELLEMENT_CONFORME.",
                "code": "INVALID_STATUS",
            }), 400
        ctl = quality_service.finalize_control(control_id, decision=decision.value)
        return jsonify(ctl.to_dict()), 200

    # Liberation manuelle d'un lot
    @bp.post("/batches/<int:batch_id>/release", endpoint="release_batch")
    @require_permission("quality.batch.release")
    def _release_batch(batch_id):
        data = request.get_json(silent=True) or {}
        reason = data.get("reason")
        batch = quality_service.release_batch_manual(batch_id, reason=reason)
        return jsonify(batch.to_dict()), 200

    return bp
