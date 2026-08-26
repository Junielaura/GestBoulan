from collections import Counter
from datetime import datetime, timezone

from app.errors.exceptions import (
    ConflictError, NotFoundError, ValidationError,
)
from app.extensions import db
from app.models.production import ProductionOrder
from app.models.quality import (
    QualityControl, QualityControlStatus, QualityCriterion,
    QualityCriterionCategory, QualityCriterionType,
    QualityResult, QualityResultStatus, QualityTargetType,
)
from app.models.stock import StockBatch
from app.services import stock_service, traceability_service
from app.utils.audit import audit


_REF_LOCK_KEY = 45


def _lock_qc_ref():
    from sqlalchemy import text
    db.session.execute(
        text("SELECT pg_advisory_xact_lock(:key)"),
        {"key": _REF_LOCK_KEY},
    )


def _next_control_reference():
    from sqlalchemy import Integer, cast, func
    _lock_qc_ref()
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    like = f"QC-{today}-%"
    max_suffix = db.session.query(
        func.max(cast(func.right(QualityControl.reference, 4), Integer))
    ).filter(QualityControl.reference.like(like)).scalar()
    nxt = (max_suffix or 0) + 1
    return f"QC-{today}-{nxt:04d}"


def _get_criterion_or_404(criterion_id):
    crit = db.session.get(QualityCriterion, criterion_id)
    if not crit:
        raise NotFoundError("Critere qualite introuvable.", code="QUALITY_CRITERION_NOT_FOUND")
    return crit


def _get_control_or_404(control_id):
    ctl = db.session.get(QualityControl, control_id)
    if not ctl:
        raise NotFoundError("Controle qualite introuvable.", code="QUALITY_CONTROL_NOT_FOUND")
    return ctl


def _validate_target(target_type, batch_id, order_id):
    if target_type == QualityTargetType.BATCH:
        if batch_id is None:
            raise ValidationError("Un controle BATCH requiert un batch_id.", code="CONTROL_TARGET_REQUIRED")
        if not db.session.get(StockBatch, batch_id):
            raise NotFoundError("Lot introuvable.", code="BATCH_NOT_FOUND")
    elif target_type == QualityTargetType.ORDER:
        if order_id is None:
            raise ValidationError("Un controle ORDER requiert un order_id.", code="CONTROL_TARGET_REQUIRED")
        if not db.session.get(ProductionOrder, order_id):
            raise NotFoundError("Ordre de fabrication introuvable.", code="PRODUCTION_ORDER_NOT_FOUND")
    else:
        raise ValidationError("Type de cible invalide.", code="INVALID_TARGET_TYPE")


# ---------------------------------------------------------------------------
# Criteres
# ---------------------------------------------------------------------------
def list_criteria(target_type=None, is_active=None):
    q = QualityCriterion.query
    if target_type is not None:
        if isinstance(target_type, str):
            target_type = QualityTargetType(target_type)
        q = q.filter(QualityCriterion.target_type == target_type)
    if is_active is not None:
        q = q.filter(QualityCriterion.is_active == is_active)
    return [c.to_dict() for c in q.order_by(QualityCriterion.code.asc()).all()]


def create_criterion(data):
    code = (data.get("code") or "").strip()
    if not code:
        raise ValidationError("Le code est requis.", code="VALIDATION_ERROR")
    if QualityCriterion.query.filter_by(code=code).first():
        raise ConflictError("Un critere avec ce code existe deja.", code="QUALITY_CRITERION_CONFLICT")
    crit = QualityCriterion(
        code=code,
        label=data["label"],
        target_type=QualityTargetType(data["target_type"]),
        category=QualityCriterionCategory[data["category"]],
        criterion_type=QualityCriterionType[data["criterion_type"]],
        value_min=data.get("value_min"),
        value_max=data.get("value_max"),
        unit=data.get("unit"),
        is_active=data.get("is_active", True),
    )
    db.session.add(crit)
    audit("create", "quality", "QualityCriterion", crit.id, new_values={"code": crit.code})
    db.session.commit()
    return crit


def update_criterion(criterion_id, data):
    crit = _get_criterion_or_404(criterion_id)
    for field in ("label", "value_min", "value_max", "unit", "is_active"):
        if field in data:
            setattr(crit, field, data[field])
    if "category" in data:
        crit.category = QualityCriterionCategory[data["category"]]
    if "criterion_type" in data:
        crit.criterion_type = QualityCriterionType[data["criterion_type"]]
    db.session.add(crit)
    audit("update", "quality", "QualityCriterion", crit.id)
    db.session.commit()
    return crit


# ---------------------------------------------------------------------------
# Controles
# ---------------------------------------------------------------------------
def list_controls(target_type=None, batch_id=None, order_id=None, status=None, page=1, limit=20):
    q = QualityControl.query
    if target_type is not None:
        if isinstance(target_type, str):
            target_type = QualityTargetType(target_type)
        q = q.filter(QualityControl.target_type == target_type)
    if batch_id is not None:
        q = q.filter(QualityControl.batch_id == batch_id)
    if order_id is not None:
        q = q.filter(QualityControl.order_id == order_id)
    if status is not None:
        if isinstance(status, str):
            status = QualityControlStatus(status)
        q = q.filter(QualityControl.status == status)
    total = q.count()
    items = (
        q.order_by(QualityControl.created_at.desc())
        .limit(limit).offset((page - 1) * limit).all()
    )
    return {"items": [c.to_dict() for c in items], "total": total, "page": page, "limit": limit}


def get_control(control_id):
    return _get_control_or_404(control_id)


def create_control(data, user_id=None):
    target_type_raw = data.get("target_type")
    target_type = QualityTargetType(target_type_raw)
    batch_id = data.get("batch_id")
    order_id = data.get("order_id")
    _validate_target(target_type, batch_id, order_id)
    criterion_ids = data.get("criterion_ids") or []
    criteria = []
    for cid in criterion_ids:
        crit = _get_criterion_or_404(cid)
        if crit.target_type != target_type:
            raise ValidationError(
                f"Le critere {crit.code} n'est pas applicable a la cible {target_type.value}.",
                code="CRITERION_TARGET_MISMATCH",
            )
        criteria.append(crit)
    ctl = QualityControl(
        reference=_next_control_reference(),
        target_type=target_type,
        batch_id=batch_id,
        order_id=order_id,
        status=QualityControlStatus.DRAFT,
        criterion_ids=[c.id for c in criteria],
    )
    db.session.add(ctl)
    audit("create", "quality", "QualityControl", ctl.id, new_values={"reference": ctl.reference, "user_id": user_id})
    db.session.commit()
    return ctl


def record_result(control_id, data):
    ctl = _get_control_or_404(control_id)
    if ctl.status != QualityControlStatus.DRAFT:
        raise ConflictError(
            "Impossible d'enregistrer un resultat sur un controle finalise.",
            code="CONTROL_NOT_OPEN",
        )
    criterion = _get_criterion_or_404(data["criterion_id"])
    if criterion.id not in (ctl.criterion_ids or []):
        raise ValidationError(
            "Le critere n'est pas rattache a ce controle.",
            code="CRITERION_NOT_IN_CONTROL",
        )
    existing = next((r for r in ctl.results if r.criterion_id == criterion.id), None)
    if existing is not None:
        existing.result = QualityResultStatus(data["result"])
        existing.value = data.get("value")
        existing.notes = data.get("notes")
    else:
        res = QualityResult(
            control_id=ctl.id,
            criterion_id=criterion.id,
            result=QualityResultStatus(data["result"]),
            value=data.get("value"),
            notes=data.get("notes"),
        )
        db.session.add(res)
    audit("record_result", "quality", "QualityControl", ctl.id, new_values={"criterion_id": criterion.id})
    db.session.commit()
    return ctl


def finalize_control(control_id, user_id=None, decision=None):
    ctl = _get_control_or_404(control_id)
    if ctl.status != QualityControlStatus.DRAFT:
        raise ConflictError(
            "Seul un controle brouillon peut etre finalise.",
            code="CONTROL_NOT_FINALISABLE",
        )
    if decision is None:
        expected = set(ctl.criterion_ids or [])
        recorded = {r.criterion_id for r in ctl.results}
        if expected != recorded:
            raise ValidationError(
                "Tous les criteres doivent avoir un resultat avant finalisation.",
                code="MISSING_RESULTS",
            )
        overall = ctl.compute_overall()
    else:
        overall = QualityResultStatus(decision)

    ctl.overall_status = overall
    ctl.status = QualityControlStatus.FINALISED

    if ctl.target_type == QualityTargetType.BATCH and ctl.batch_id is not None:
        if overall in (QualityResultStatus.NON_CONFORME, QualityResultStatus.PARTIELLEMENT_CONFORME):
            stock_service.block_batch(
                ctl.batch_id,
                reason=f"QC {ctl.reference} {overall.value}",
                user_id=user_id,
            )
            try:
                traceability_service.impact_of_blocked_batch(
                    ctl.batch_id, apply=True,
                    reason=f"QC {ctl.reference} {overall.value}",
                    user_id=user_id,
                )
            except ValidationError:
                pass
        else:
            stock_service.release_batch(
                ctl.batch_id,
                reason=f"QC {ctl.reference} {overall.value}",
                user_id=user_id,
            )

    audit("finalize", "quality", "QualityControl", ctl.id,
          new_values={"overall": overall.value, "user_id": user_id})
    db.session.commit()
    return ctl


def release_batch_manual(batch_id, reason=None, user_id=None):
    """Liberation manuelle d'un lot par la qualite (indépendante d'un QC)."""
    if not reason or not str(reason).strip():
        raise ValidationError("Un motif de liberation est requis.", code="INVALID_RELEASE_REASON")
    return stock_service.release_batch(batch_id, reason=reason, user_id=user_id)
