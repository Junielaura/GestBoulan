import pytest

from app.errors.exceptions import ConflictError, ForbiddenError, ValidationError
from app.extensions import db
from app.models.production import ProductionOrder, ProductionOrderStatus
from app.models.quality import (
    QualityControl, QualityControlStatus, QualityCriterion,
    QualityCriterionCategory, QualityCriterionType, QualityResultStatus,
    QualityTargetType,
)
from app.models.reference import Product, RawMaterial
from app.models.stock import StockBatch


def _seed_quality(app):
    from app.services.seed_service import seed_quality_demo
    with app.app_context():
        seed_quality_demo()


def test_quality_lock_key_differs_from_production():
    from app.services import quality_service, production_service
    assert quality_service._REF_LOCK_KEY != production_service._REF_LOCK_ORDERS


def test_create_control_requires_target(app):
    from app.services import quality_service
    with app.app_context():
        _seed_quality(app)
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        payload = {"target_type": "BATCH", "criterion_ids": [criterion_id]}
        with pytest.raises(ValidationError) as exc:
            quality_service.create_control(payload)
        assert exc.value.code == "CONTROL_TARGET_REQUIRED"


def test_create_control_batch_ok(app):
    from app.services import quality_service, stock_service
    with app.app_context():
        _seed_quality(app)
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        batch = stock_service.create_batch(material_id=rm.id)
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        payload = {
            "target_type": "BATCH",
            "batch_id": batch.id,
            "criterion_ids": [criterion_id],
        }
        ctl = quality_service.create_control(payload)
        assert ctl.batch_id == batch.id
        assert ctl.target_type == QualityTargetType.BATCH


def test_create_control_order_ok(app):
    from app.services import quality_service
    from app.models.quality import QualityTargetType
    with app.app_context():
        _seed_quality(app)
        order = ProductionOrder.query.filter_by(reference="OF-SEED-200").first()
        order_criterion = QualityCriterion(
            code="QC-ORDER-001", label="Conformite OF",
            target_type=QualityTargetType.ORDER,
            category=QualityCriterionCategory.COMPLIANCE,
            criterion_type=QualityCriterionType.BOOLEAN,
        )
        db.session.add(order_criterion)
        db.session.commit()
        payload = {
            "target_type": "ORDER",
            "order_id": order.id,
            "criterion_ids": [order_criterion.id],
        }
        ctl = quality_service.create_control(payload)
        assert ctl.order_id == order.id


def test_finalize_non_conforme_blocks_batch(app):
    from app.services import quality_service, stock_service
    from app.services.seed_service import seed_traceability_demo
    with app.app_context():
        _seed_quality(app)
        seed_traceability_demo()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        batch = stock_service.create_batch(material_id=rm.id)
        prod = Product.query.filter_by(reference="P-PAIN-001").first()
        order = ProductionOrder.query.filter_by(reference="OF-SEED-TRACE-200").first()
        finished_batch = StockBatch(
            reference="LOT-FIN-QC",
            product_id=prod.id,
            production_order_id=order.id,
            location_id=batch.location_id,
            external_reference="LOT-QC-FIN",
        )
        db.session.add(finished_batch)
        db.session.commit()
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        ctl = quality_service.create_control({
            "target_type": "BATCH",
            "batch_id": finished_batch.id,
            "criterion_ids": [criterion_id],
        })
        quality_service.record_result(ctl.id, {"criterion_id": criterion_id, "result": "NON_CONFORME"})
        result = quality_service.finalize_control(ctl.id)
        assert result.overall_status == QualityResultStatus.NON_CONFORME
        reloaded = db.session.get(StockBatch, finished_batch.id)
        assert reloaded.blocked is True


def test_finalize_conforme_releases_batch(app):
    from app.services import quality_service, stock_service
    from app.services.seed_service import seed_traceability_demo
    with app.app_context():
        _seed_quality(app)
        seed_traceability_demo()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        batch = stock_service.create_batch(material_id=rm.id)
        prod = Product.query.filter_by(reference="P-PAIN-001").first()
        order = ProductionOrder.query.filter_by(reference="OF-SEED-TRACE-200").first()
        if order is None:
            pytest.skip("OF-SEED-TRACE-200 not found - run seed_traceability_demo first")
        finished_batch = StockBatch(
            reference="LOT-FIN-QC-CONF",
            product_id=prod.id,
            production_order_id=order.id,
            location_id=batch.location_id,
            external_reference="LOT-QC-FIN-CONF",
            blocked=True,
        )
        db.session.add(finished_batch)
        db.session.commit()
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        ctl = quality_service.create_control({
            "target_type": "BATCH",
            "batch_id": finished_batch.id,
            "criterion_ids": [criterion_id],
        })
        quality_service.record_result(ctl.id, {"criterion_id": criterion_id, "result": "CONFORME"})
        result = quality_service.finalize_control(ctl.id)
        assert result.overall_status == QualityResultStatus.CONFORME
        reloaded = db.session.get(StockBatch, finished_batch.id)
        assert reloaded.blocked is False


def test_record_result_requires_open_control(app):
    from app.services import quality_service
    from app.services.seed_service import seed_traceability_demo
    from app.services.stock_service import _default_location_id
    with app.app_context():
        _seed_quality(app)
        seed_traceability_demo()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        batch = StockBatch(
            reference="LOT-QC-OPEN",
            material_id=rm.id,
            location_id=_default_location_id(),
            external_reference="LOT-QC-REC-OPEN",
        )
        db.session.add(batch)
        db.session.commit()
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        ctl = quality_service.create_control({
            "target_type": "BATCH",
            "batch_id": batch.id,
            "criterion_ids": [criterion_id],
        })
        ctl.status = QualityControlStatus.FINALISED
        db.session.add(ctl)
        db.session.commit()
        with pytest.raises(ConflictError):
            quality_service.record_result(ctl.id, {"criterion_id": criterion_id, "result": "CONFORME"})


def test_batching_blocked_prevents_consume(app):
    from app.services import production_service, stock_service
    with app.app_context():
        _seed_quality(app)
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        batch = stock_service.create_batch(material_id=rm.id)
        batch.blocked = True
        db.session.add(batch)
        db.session.commit()
        order = ProductionOrder.query.filter_by(reference="OF-SEED-TRACE-200").first()
        if order is None:
            pytest.skip("OF-SEED-TRACE-200 not found - run seed_traceability_demo first")
        if order.status == ProductionOrderStatus.BROUILLON:
            order.status = ProductionOrderStatus.EN_PRODUCTION
            db.session.add(order)
            db.session.commit()
        with pytest.raises(ConflictError) as exc:
            production_service.consume(order.id, [{"raw_material_id": rm.id, "qty": "1", "batch_id": batch.id}])
        assert exc.value.code == "BATCH_BLOCKED"