from collections import Counter
from datetime import datetime, timezone
import enum

from app.extensions import db


class QualityResultStatus(str, enum.Enum):
    CONFORME = "CONFORME"
    NON_CONFORME = "NON_CONFORME"
    PARTIELLEMENT_CONFORME = "PARTIELLEMENT_CONFORME"


class QualityControlStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    FINALISED = "FINALISED"


class QualityTargetType(str, enum.Enum):
    BATCH = "BATCH"
    ORDER = "ORDER"


class QualityCriterionCategory(str, enum.Enum):
    APPEARANCE = "APPEARANCE"
    PHYSICAL = "PHYSICAL"
    COMPLIANCE = "COMPLIANCE"


class QualityCriterionType(str, enum.Enum):
    NUMERIC = "NUMERIC"
    CHOICE = "CHOICE"
    BOOLEAN = "BOOLEAN"


class QualityCriterion(db.Model):
    __tablename__ = "quality_criteria"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False)
    target_type = db.Column(
        db.Enum(QualityTargetType, name="qualitytargettype"),
        nullable=False,
    )
    category = db.Column(
        db.Enum(QualityCriterionCategory, name="qualitycriterioncategory"),
        nullable=False,
    )
    criterion_type = db.Column(
        db.Enum(QualityCriterionType, name="qualitycriteriontype"),
        nullable=False,
    )
    value_min = db.Column(db.Numeric(14, 3), nullable=True)
    value_max = db.Column(db.Numeric(14, 3), nullable=True)
    unit = db.Column(db.String(20), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "target_type": self.target_type.value if isinstance(self.target_type, QualityTargetType) else self.target_type,
            "category": self.category.value if isinstance(self.category, QualityCriterionCategory) else self.category,
            "criterion_type": self.criterion_type.value if isinstance(self.criterion_type, QualityCriterionType) else self.criterion_type,
            "value_min": float(self.value_min) if self.value_min is not None else None,
            "value_max": float(self.value_max) if self.value_max is not None else None,
            "unit": self.unit,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class QualityControl(db.Model):
    __tablename__ = "quality_controls"
    __table_args__ = (
        db.CheckConstraint(
            "(batch_id IS NOT NULL)::int + (order_id IS NOT NULL)::int = 1",
            name="ck_control_target_xor",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    target_type = db.Column(
        db.Enum(QualityTargetType, name="qualitytargettype"),
        nullable=False,
    )
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=True, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id"), nullable=True, index=True)
    status = db.Column(
        db.Enum(QualityControlStatus, name="qualitycontrolstatus"),
        nullable=False,
        default=QualityControlStatus.DRAFT,
    )
    criterion_ids = db.Column(db.JSON, nullable=False)
    overall_status = db.Column(
        db.Enum(QualityResultStatus, name="qualityresultstatus"),
        nullable=True,
    )
    release_reason = db.Column(db.String(255), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    results = db.relationship("QualityResult", backref="control", lazy="selectin", cascade="all, delete-orphan")

    def compute_overall(self):
        statuses = Counter(r.result for r in self.results)
        if QualityResultStatus.NON_CONFORME in statuses:
            return QualityResultStatus.NON_CONFORME
        if QualityResultStatus.PARTIELLEMENT_CONFORME in statuses:
            return QualityResultStatus.PARTIELLEMENT_CONFORME
        return QualityResultStatus.CONFORME

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "target_type": self.target_type.value if isinstance(self.target_type, QualityTargetType) else self.target_type,
            "batch_id": self.batch_id,
            "order_id": self.order_id,
            "status": self.status.value if isinstance(self.status, QualityControlStatus) else self.status,
            "criterion_ids": self.criterion_ids,
            "overall_status": self.overall_status.value if isinstance(self.overall_status, QualityResultStatus) else self.overall_status,
            "release_reason": self.release_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "results": [r.to_dict() for r in self.results],
        }


class QualityResult(db.Model):
    __tablename__ = "quality_results"
    __table_args__ = (
        db.UniqueConstraint("control_id", "criterion_id", name="uq_control_criterion"),
    )

    id = db.Column(db.Integer, primary_key=True)
    control_id = db.Column(
        db.Integer,
        db.ForeignKey("quality_controls.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    criterion_id = db.Column(
        db.Integer,
        db.ForeignKey("quality_criteria.id"),
        nullable=False,
        index=True,
    )
    result = db.Column(
        db.Enum(QualityResultStatus, name="qualityresultstatus"),
        nullable=False,
    )
    value = db.Column(db.String(80), nullable=True)
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    criterion = db.relationship("QualityCriterion", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "control_id": self.control_id,
            "criterion_id": self.criterion_id,
            "result": self.result.value if isinstance(self.result, QualityResultStatus) else self.result,
            "value": self.value,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
