import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.production import ProductionOrder
from app.models.quality import (
    QualityControl,
    QualityControlStatus,
    QualityCriterion,
    QualityCriterionCategory,
    QualityCriterionType,
    QualityResult,
    QualityResultStatus,
    QualityTargetType,
)
from app.models.reference import Product, RawMaterial
from app.models.stock import StockBatch, StockLocation


def _order_id(app, reference="OF-SEED-200"):
    with app.app_context():
        order = ProductionOrder.query.filter_by(reference=reference).first()
        return order.id


def _product_id(app, reference="P-PAIN-001"):
    with app.app_context():
        return Product.query.filter_by(reference=reference).first().id


def _material_id(app, reference="M-FAR-001"):
    with app.app_context():
        return RawMaterial.query.filter_by(reference=reference).first().id


def _default_location_id(app):
    with app.app_context():
        return StockLocation.query.filter_by(is_default=True).first().id


def _make_criterion(app, code="QC-CRIT-MAKE", **overrides):
    with app.app_context():
        fields = dict(
            code=code,
            label="Aspect",
            target_type=QualityTargetType.BATCH,
            category=QualityCriterionCategory.APPEARANCE,
            criterion_type=QualityCriterionType.NUMERIC,
        )
        fields.update(overrides)
        criterion = QualityCriterion(**fields)
        db.session.add(criterion)
        db.session.commit()
        return criterion.id


def _make_control(app, reference="QC-MAKE", order_id=None, **overrides):
    with app.app_context():
        if order_id is None:
            order_id = _order_id(app)
        fields = dict(
            reference=reference,
            target_type=QualityTargetType.ORDER,
            order_id=order_id,
            criterion_ids=[],
        )
        fields.update(overrides)
        control = QualityControl(**fields)
        db.session.add(control)
        db.session.commit()
        return control.id


def test_create_criterion_unique_code(app):
    with app.app_context():
        criterion = QualityCriterion(
            code="QC-DUP-001", label="Aspect",
            target_type=QualityTargetType.BATCH,
            category=QualityCriterionCategory.APPEARANCE,
            criterion_type=QualityCriterionType.NUMERIC,
        )
        db.session.add(criterion)
        db.session.commit()

        duplicate = QualityCriterion(
            code="QC-DUP-001", label="Other",
            target_type=QualityTargetType.ORDER,
            category=QualityCriterionCategory.COMPLIANCE,
            criterion_type=QualityCriterionType.BOOLEAN,
        )
        db.session.add(duplicate)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_control_unique_reference(app):
    with app.app_context():
        order_id = _order_id(app)
        first = QualityControl(
            reference="QC-DUP-REF", target_type=QualityTargetType.ORDER,
            order_id=order_id, criterion_ids=[],
        )
        db.session.add(first)
        db.session.commit()

        second = QualityControl(
            reference="QC-DUP-REF", target_type=QualityTargetType.ORDER,
            order_id=order_id, criterion_ids=[],
        )
        db.session.add(second)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_result_unique_control_criterion(app):
    with app.app_context():
        order_id = _order_id(app)
        criterion_id = _make_criterion(app, code="QC-RESULT-001")
        control = QualityControl(
            reference="QC-RESULT", target_type=QualityTargetType.ORDER,
            order_id=order_id, criterion_ids=[criterion_id],
        )
        db.session.add(control)
        db.session.commit()

        first = QualityResult(
            control_id=control.id, criterion_id=criterion_id,
            result=QualityResultStatus.CONFORME,
        )
        second = QualityResult(
            control_id=control.id, criterion_id=criterion_id,
            result=QualityResultStatus.NON_CONFORME,
        )
        db.session.add(first)
        db.session.add(second)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_overall_status_all_conforme(app):
    with app.app_context():
        order_id = _order_id(app)
        c1 = _make_criterion(app, code="QC-OVER-C1")
        c2 = _make_criterion(app, code="QC-OVER-C2")
        control = QualityControl(
            reference="QC-OVER-A", target_type=QualityTargetType.ORDER,
            order_id=order_id, criterion_ids=[c1, c2],
        )
        db.session.add(control)
        db.session.commit()

        db.session.add(QualityResult(control_id=control.id, criterion_id=c1, result=QualityResultStatus.CONFORME))
        db.session.add(QualityResult(control_id=control.id, criterion_id=c2, result=QualityResultStatus.CONFORME))
        db.session.commit()

        assert control.compute_overall() == QualityResultStatus.CONFORME


def test_overall_status_has_non_conforme(app):
    with app.app_context():
        order_id = _order_id(app)
        c1 = _make_criterion(app, code="QC-OVER-NC1")
        c2 = _make_criterion(app, code="QC-OVER-NC2")
        control = QualityControl(
            reference="QC-OVER-B", target_type=QualityTargetType.ORDER,
            order_id=order_id, criterion_ids=[c1, c2],
        )
        db.session.add(control)
        db.session.commit()

        db.session.add(QualityResult(control_id=control.id, criterion_id=c1, result=QualityResultStatus.CONFORME))
        db.session.add(QualityResult(control_id=control.id, criterion_id=c2, result=QualityResultStatus.NON_CONFORME))
        db.session.commit()

        assert control.compute_overall() == QualityResultStatus.NON_CONFORME


def test_overall_status_partiellement(app):
    with app.app_context():
        order_id = _order_id(app)
        c1 = _make_criterion(app, code="QC-OVER-P1")
        c2 = _make_criterion(app, code="QC-OVER-P2")
        control = QualityControl(
            reference="QC-OVER-C", target_type=QualityTargetType.ORDER,
            order_id=order_id, criterion_ids=[c1, c2],
        )
        db.session.add(control)
        db.session.commit()

        db.session.add(QualityResult(control_id=control.id, criterion_id=c1, result=QualityResultStatus.CONFORME))
        db.session.add(QualityResult(control_id=control.id, criterion_id=c2, result=QualityResultStatus.PARTIELLEMENT_CONFORME))
        db.session.commit()

        assert control.compute_overall() == QualityResultStatus.PARTIELLEMENT_CONFORME


def test_target_mutually_exclusive(app):
    with app.app_context():
        order_id = _order_id(app)

        neither = QualityControl(
            reference="QC-XOR-NEITHER",
            target_type=QualityTargetType.ORDER,
            batch_id=None,
            order_id=None,
            criterion_ids=[],
        )
        db.session.add(neither)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        material_id = _material_id(app)
        location_id = _default_location_id(app)
        batch = StockBatch(
            reference="LOT-QC-XOR",
            material_id=material_id,
            location_id=location_id,
        )
        db.session.add(batch)
        db.session.commit()

        both = QualityControl(
            reference="QC-XOR-BOTH",
            target_type=QualityTargetType.BATCH,
            batch_id=batch.id,
            order_id=order_id,
            criterion_ids=[],
        )
        db.session.add(both)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_control_status_defaults_to_draft(app):
    with app.app_context():
        control_id = _make_control(app, reference="QC-STATUS")
        control = db.session.get(QualityControl, control_id)
        assert control.status == QualityControlStatus.DRAFT


def test_criterion_to_dict_enums(app):
    with app.app_context():
        criterion = QualityCriterion(
            code="QC-DICT-001", label="Poids net",
            target_type=QualityTargetType.BATCH,
            category=QualityCriterionCategory.PHYSICAL,
            criterion_type=QualityCriterionType.NUMERIC,
            value_min=0, value_max=500, unit="g",
        )
        db.session.add(criterion)
        db.session.commit()
        data = criterion.to_dict()
        assert data["code"] == "QC-DICT-001"
        assert data["target_type"] == "BATCH"
        assert data["category"] == "PHYSICAL"
        assert data["criterion_type"] == "NUMERIC"
        assert data["unit"] == "g"
        assert data["is_active"] is True
