import pytest

from app.errors.exceptions import ConflictError
from app.extensions import db
from app.models.production import ProductionOrder, ProductionOrderStatus
from app.models.quality import QualityControl, QualityControlStatus, QualityTargetType, QualityCriterion
from app.models.stock import StockBatch
from app.models.reference import RawMaterial, Product
from app.services import stock_service


def _seed_quality(app):
    from app.services.seed_service import seed_quality_demo
    with app.app_context():
        seed_quality_demo()


def _build_chain_for_quality(app):
    """Construit un lot matière et un lot produit fini pour les tests QA."""
    with app.app_context():
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        prod = Product.query.filter_by(reference="P-PAIN-001").first()
        loc_id = stock_service._default_location_id()
        batch = stock_service.create_batch(material_id=rm.id, external_reference="QA-MAT")
        finished = StockBatch(
            reference="LOT-QA-FIN",
            product_id=prod.id,
            location_id=loc_id,
            external_reference="QA-FIN-PROD",
        )
        db.session.add(finished)
        db.session.commit()
        return batch.id, finished.id


def test_create_control_rbac_resp_prod(client, auth_headers, app):
    """resp_prod peut lire la liste des contrôles (qualite peut créer)."""
    with app.app_context():
        _seed_quality(app)
    batch_id, _ = _build_chain_for_quality(app)
    with app.app_context():
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id

        r_read = client.get(
            "/api/v1/quality/controls",
            headers=auth_headers("resp_prod"),
        )
        assert r_read.status_code == 200

        r_create = client.post(
            "/api/v1/quality/controls",
            headers=auth_headers("resp_prod"),
            json={
                "target_type": "BATCH",
                "batch_id": batch_id,
                "criterion_ids": [criterion_id],
            },
        )
        assert r_create.status_code == 403


def test_create_control_operateur_403(client, auth_headers, app):
    with app.app_context():
        _seed_quality(app)
    batch_id, _ = _build_chain_for_quality(app)
    with app.app_context():
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        r = client.post(
            "/api/v1/quality/controls",
            headers=auth_headers("operateur"),
            json={
                "target_type": "BATCH",
                "batch_id": batch_id,
                "criterion_ids": [criterion_id],
            },
        )
        assert r.status_code == 403


def test_finalize_control_qualite_only(client, auth_headers, app):
    from app.models.quality import QualityResult, QualityResultStatus
    with app.app_context():
        _seed_quality(app)
    batch_id, _ = _build_chain_for_quality(app)
    with app.app_context():
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        ctl = QualityControl(
            reference="QC-API-TEST",
            target_type=QualityTargetType.BATCH,
            batch_id=batch_id,
            status=QualityControlStatus.DRAFT,
            criterion_ids=[criterion_id],
        )
        db.session.add(ctl)
        db.session.flush()
        db.session.add(QualityResult(
            control_id=ctl.id,
            criterion_id=criterion_id,
            result=QualityResultStatus.CONFORME,
        ))
        db.session.commit()
        r = client.post(
            f"/api/v1/quality/controls/{ctl.id}/finalize",
            headers=auth_headers("qualite"),
        )
        assert r.status_code == 200


def test_finalize_operateur_403(client, auth_headers, app):
    with app.app_context():
        _seed_quality(app)
    batch_id, _ = _build_chain_for_quality(app)
    with app.app_context():
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        ctl = QualityControl(
            reference="QC-API-TEST-OP",
            target_type=QualityTargetType.BATCH,
            batch_id=batch_id,
            status=QualityControlStatus.DRAFT,
            criterion_ids=[criterion_id],
        )
        db.session.add(ctl)
        db.session.commit()
        r = client.post(
            f"/api/v1/quality/controls/{ctl.id}/finalize",
            headers=auth_headers("operateur"),
        )
        assert r.status_code == 403


def test_release_batch_qualite_only(client, auth_headers, app):
    with app.app_context():
        batch = stock_service.create_batch(
            material_id=RawMaterial.query.filter_by(reference="M-FAR-001").first().id,
        )
        batch.blocked = True
        db.session.add(batch)
        db.session.commit()
        r = client.post(
            f"/api/v1/quality/batches/{batch.id}/release",
            headers=auth_headers("qualite"),
            json={"reason": "Test release"},
        )
        assert r.status_code == 200
        assert db.session.get(StockBatch, batch.id).blocked is False


def test_release_batch_operateur_403(client, auth_headers, app):
    with app.app_context():
        batch = stock_service.create_batch(
            material_id=RawMaterial.query.filter_by(reference="M-FAR-001").first().id,
        )
        batch.blocked = True
        db.session.add(batch)
        db.session.commit()
        r = client.post(
            f"/api/v1/quality/batches/{batch.id}/release",
            headers=auth_headers("operateur"),
            json={"reason": "Test"},
        )
        assert r.status_code == 403


def test_list_criteria_qualite_only(client, auth_headers, app):
    with app.app_context():
        _seed_quality(app)
    r = client.get("/api/v1/quality/criteria", headers=auth_headers("qualite"))
    assert r.status_code == 200
    assert isinstance(r.get_json()["items"], list)


def test_list_criteria_operateur_403(client, auth_headers, app):
    with app.app_context():
        _seed_quality(app)
    r = client.get("/api/v1/quality/criteria", headers=auth_headers("operateur"))
    assert r.status_code == 403


def test_non_conforme_blocks_batch(app):
    from app.services.quality_service import create_control, record_result, finalize_control
    with app.app_context():
        _seed_quality(app)
        batch_id, finished_id = _build_chain_for_quality(app)
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        ctl = create_control({
            "target_type": "BATCH",
            "batch_id": finished_id,
            "criterion_ids": [criterion_id],
        })
        record_result(ctl.id, {"criterion_id": criterion_id, "result": "NON_CONFORME"})
        finalize_control(ctl.id)
        batch = db.session.get(StockBatch, finished_id)
        assert batch.blocked is True


def test_conforme_does_not_block_batch(app):
    from app.services.quality_service import create_control, record_result, finalize_control
    with app.app_context():
        _seed_quality(app)
        batch_id, finished_id = _build_chain_for_quality(app)
        batch = db.session.get(StockBatch, finished_id)
        batch.blocked = True
        db.session.add(batch)
        db.session.commit()
        criterion_id = QualityCriterion.query.filter_by(code="QC-ASP-001").first().id
        ctl = create_control({
            "target_type": "BATCH",
            "batch_id": finished_id,
            "criterion_ids": [criterion_id],
        })
        record_result(ctl.id, {"criterion_id": criterion_id, "result": "CONFORME"})
        finalize_control(ctl.id)
        batch = db.session.get(StockBatch, finished_id)
        assert batch.blocked is False