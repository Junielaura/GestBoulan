import pytest
from decimal import Decimal

from app.errors.exceptions import NotFoundError
from app.extensions import db
from app.models.production import (
    ProductionConsumption, ProductionOrder, ProductionOrderStatus, ProductionOutput,
)
from app.models.reference import Product, RawMaterial, Unit
from app.models.stock import StockBatch
from app.services import stock_service


def _unit_id(app):
    with app.app_context():
        return db.session.query(Unit).first().id


def _build_chain(app):
    with app.app_context():
        unit_id = _unit_id(app)
        farine = RawMaterial(reference="TAPI-RM-FAR", label="Farine", unit_id=unit_id, is_active=True)
        pain = Product(reference="TAPI-P-PAIN", label="Pain", unit_id=unit_id, is_active=True)
        db.session.add_all([farine, pain])
        db.session.flush()
        order = ProductionOrder(
            reference="OF-TAPI-0001", product_id=pain.id, recipe_version_id=1,
            qty_prevue=Decimal("10"), qty_produite=Decimal("0"), qty_rejetee=Decimal("0"),
            pertes_qty=Decimal("0"), operateurs=1, status=ProductionOrderStatus.EN_PRODUCTION,
            priority=5, is_urgent=False,
        )
        db.session.add(order)
        db.session.flush()
        b_farine = stock_service.create_batch(material_id=farine.id, external_reference="TAPI-EXT-F", commit=True)
        b_pain = stock_service.create_batch(product_id=pain.id, external_reference="TAPI-EXT-P", commit=True)
        b_pain.production_order_id = order.id
        b_pain.reference = "LOT-TAPI-EXT-P"
        db.session.add(b_pain)
        db.session.add(ProductionConsumption(
            production_order_id=order.id, raw_material_id=farine.id,
            batch_id=b_farine.id, qty=Decimal("5"),
        ))
        db.session.add(ProductionOutput(
            production_order_id=order.id, product_id=pain.id,
            batch_id=b_pain.id, qty=Decimal("10"),
        ))
        db.session.commit()
        return b_farine.id, b_pain.id


def test_upstream_requires_permission(client, auth_headers, app):
    farine_id, pain_id = _build_chain(app)
    r = client.get(f"/api/v1/traceability/batch/{pain_id}/upstream", headers=auth_headers("operateur"))
    assert r.status_code == 403
    r = client.get(f"/api/v1/traceability/batch/{pain_id}/upstream", headers=auth_headers("resp_prod"))
    assert r.status_code == 200
    assert r.get_json()["batch"]["id"] == pain_id


def test_downstream_rbac(client, auth_headers, app):
    farine_id, pain_id = _build_chain(app)
    r = client.get(f"/api/v1/traceability/batch/{farine_id}/downstream", headers=auth_headers("magasinier"))
    assert r.status_code == 200
    assert any(u["output_batch"]["id"] == pain_id for u in r.get_json()["used_in"])


def test_block_cascade_requires_quality_block(client, auth_headers, app):
    farine_id, pain_id = _build_chain(app)
    # magasinier a traceability.read mais pas quality.block
    r = client.post(
        f"/api/v1/traceability/batch/{farine_id}/block-cascade",
        headers=auth_headers("magasinier"), json={"reason": "test"},
    )
    assert r.status_code == 403
    # responsable qualite peut bloquer
    r = client.post(
        f"/api/v1/traceability/batch/{farine_id}/block-cascade",
        headers=auth_headers("qualite"), json={"reason": "Non conforme"},
    )
    assert r.status_code == 200
    assert r.get_json()["applied"] is True
    with app.app_context():
        assert db.session.get(StockBatch, pain_id).blocked is True
        assert db.session.get(StockBatch, farine_id).blocked is True


def test_block_cascade_requires_reason(client, auth_headers, app):
    farine_id, pain_id = _build_chain(app)
    r = client.post(
        f"/api/v1/traceability/batch/{farine_id}/block-cascade",
        headers=auth_headers("qualite"), json={"reason": ""},
    )
    assert r.status_code == 422


def test_trace_by_order(client, auth_headers, app):
    farine_id, pain_id = _build_chain(app)
    with app.app_context():
        order = db.session.query(ProductionOrder).filter_by(reference="OF-TAPI-0001").first()
    r = client.get(f"/api/v1/traceability/order/{order.id}", headers=auth_headers("resp_prod"))
    assert r.status_code == 200
    assert len(r.get_json()["inputs"]) == 1
    assert len(r.get_json()["outputs"]) == 1


def test_block_impact_preview(client, auth_headers, app):
    farine_id, pain_id = _build_chain(app)
    r = client.get(f"/api/v1/traceability/batch/{farine_id}/block-impact", headers=auth_headers("qualite"))
    assert r.status_code == 200
    assert any(d["batch_id"] == pain_id for d in r.get_json()["impacted"])
