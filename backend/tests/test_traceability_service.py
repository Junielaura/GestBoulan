import pytest
from decimal import Decimal

from app.errors.exceptions import NotFoundError, ValidationError
from app.extensions import db
from app.models.production import (
    ProductionConsumption, ProductionOrder, ProductionOrderStatus, ProductionOutput,
)
from app.models.reference import Product, RawMaterial, Unit
from app.models.stock import StockBatch
from app.services import stock_service, traceability_service


@pytest.fixture(autouse=True)
def _ctx(app):
    with app.app_context():
        yield


def _unit_id():
    return db.session.query(Unit).first().id


def _rm(ref, label):
    rm = RawMaterial(reference=ref, label=label, unit_id=_unit_id(), is_active=True)
    db.session.add(rm)
    db.session.flush()
    return rm


def _prod(ref, label):
    p = Product(reference=ref, label=label, unit_id=_unit_id(), is_active=True)
    db.session.add(p)
    db.session.flush()
    return p


_ORDER_SEQ = {"n": 0}


def _order(product_id):
    _ORDER_SEQ["n"] += 1
    order = ProductionOrder(
        reference=f"OF-TRAC-{_ORDER_SEQ['n']:04d}", product_id=product_id, recipe_version_id=1,
        qty_prevue=Decimal("10"), qty_produite=Decimal("0"), qty_rejetee=Decimal("0"),
        pertes_qty=Decimal("0"), operateurs=1, status=ProductionOrderStatus.EN_PRODUCTION,
        priority=5, is_urgent=False,
    )
    db.session.add(order)
    db.session.flush()
    return order


def _material_batch(rm_id, ext):
    return stock_service.create_batch(material_id=rm_id, external_reference=ext, commit=True)


def _finished_batch(product_id, order_id, ext, qty=Decimal("10")):
    b = stock_service.create_batch(product_id=product_id, external_reference=ext, commit=True)
    b.production_order_id = order_id
    b.reference = "LOT-" + ext
    db.session.add(b)
    db.session.add(ProductionOutput(
        production_order_id=order_id, product_id=product_id, batch_id=b.id, qty=qty,
    ))
    db.session.commit()
    return b


def _link(order_id, material_batch_id, product_batch_id, rm_id, product_id, qty_in, qty_out):
    db.session.add(ProductionConsumption(
        production_order_id=order_id, raw_material_id=rm_id,
        batch_id=material_batch_id, qty=Decimal(str(qty_in)),
    ))
    db.session.commit()


def test_upstream_single_level(app):
    farine = _rm("TRAC-RM-FAR", "Farine")
    levure = _rm("TRAC-RM-LEV", "Levure")
    pain = _prod("TRAC-P-PAIN", "Pain")
    order = _order(pain.id)
    b_farine = _material_batch(farine.id, "EXT-F")
    b_levure = _material_batch(levure.id, "EXT-L")
    b_pain = _finished_batch(pain.id, order.id, "EXT-P")
    _link(order.id, b_farine.id, b_pain.id, farine.id, pain.id, 5, 10)
    _link(order.id, b_levure.id, b_pain.id, levure.id, pain.id, 1, 10)

    res = traceability_service.upstream_trace(b_pain.id)
    comp_refs = {c["batch"]["external_reference"] for c in res["components"]}
    assert res["batch"]["id"] == b_pain.id
    assert {"EXT-F", "EXT-L"} <= comp_refs
    assert len(res["production_orders"]) == 1


def test_downstream_single_level(app):
    farine = _rm("TRAC2-RM-FAR", "Farine")
    pain = _prod("TRAC2-P-PAIN", "Pain")
    order = _order(pain.id)
    b_farine = _material_batch(farine.id, "EXT-F2")
    b_pain = _finished_batch(pain.id, order.id, "EXT-P2")
    _link(order.id, b_farine.id, b_pain.id, farine.id, pain.id, 5, 10)

    res = traceability_service.downstream_trace(b_farine.id)
    out_refs = {u["output_batch"]["external_reference"] for u in res["used_in"]}
    assert res["batch"]["id"] == b_farine.id
    assert "EXT-P2" in out_refs


def test_multilevel_chain(app):
    farine = _rm("TRAC3-RM-FAR", "Farine")
    pain = _prod("TRAC3-P-DEMI", "Demi")
    final = _prod("TRAC3-P-FINAL", "Final")
    order1 = _order(pain.id)
    order2 = _order(final.id)
    b_farine = _material_batch(farine.id, "EXT-F3")
    b_demi = _finished_batch(pain.id, order1.id, "EXT-D3")
    b_final = _finished_batch(final.id, order2.id, "EXT-FN3")
    _link(order1.id, b_farine.id, b_demi.id, farine.id, pain.id, 5, 10)
    _link(order2.id, b_demi.id, b_final.id, pain.id, final.id, 10, 8)

    up = traceability_service.upstream_trace(b_final.id)
    seen = set()

    def _walk(node):
        seen.add(node["batch"]["id"])
        for c in node.get("components", []):
            if c.get("upstream"):
                _walk(c["upstream"])
            seen.add(c["batch"]["id"])
    _walk(up)
    assert b_farine.id in seen and b_demi.id in seen and b_final.id in seen

    down = traceability_service.downstream_trace(b_farine.id)
    refs = set()

    def _dw(n):
        for u in n.get("used_in", []):
            refs.add(u["output_batch"]["id"])
            if u.get("downstream"):
                _dw(u["downstream"])
    _dw(down)
    assert b_demi.id in refs and b_final.id in refs


def test_trace_by_order(app):
    farine = _rm("TRAC4-RM-FAR", "Farine")
    levure = _rm("TRAC4-RM-LEV", "Levure")
    pain = _prod("TRAC4-P-PAIN", "Pain")
    order = _order(pain.id)
    b_farine = _material_batch(farine.id, "EXT-F4")
    b_levure = _material_batch(levure.id, "EXT-L4")
    b_pain = _finished_batch(pain.id, order.id, "EXT-P4")
    _link(order.id, b_farine.id, b_pain.id, farine.id, pain.id, 5, 10)
    _link(order.id, b_levure.id, b_pain.id, levure.id, pain.id, 1, 10)

    res = traceability_service.trace_by_order(order.id)
    assert res["order"]["id"] == order.id
    assert len(res["inputs"]) == 2
    assert len(res["outputs"]) == 1


def test_impact_apply_and_idempotent(app):
    farine = _rm("TRAC5-RM-FAR", "Farine")
    pain = _prod("TRAC5-P-PAIN", "Pain")
    order = _order(pain.id)
    b_farine = _material_batch(farine.id, "EXT-F5")
    b_pain = _finished_batch(pain.id, order.id, "EXT-P5")
    _link(order.id, b_farine.id, b_pain.id, farine.id, pain.id, 5, 10)

    preview = traceability_service.impact_of_blocked_batch(b_farine.id, apply=False)
    assert any(d["batch_id"] == b_pain.id for d in preview["impacted"])
    assert preview["applied"] is False

    applied = traceability_service.impact_of_blocked_batch(b_farine.id, apply=True, reason="Non conforme")
    assert applied["applied"] is True
    assert db.session.get(StockBatch, b_farine.id).blocked is True
    assert db.session.get(StockBatch, b_pain.id).blocked is True

    again = traceability_service.impact_of_blocked_batch(b_farine.id, apply=True, reason="Non conforme")
    assert again["applied"] is True


def test_impact_apply_requires_reason(app):
    farine = _rm("TRAC6-RM-FAR", "Farine")
    b_farine = _material_batch(farine.id, "EXT-F6")
    with pytest.raises(ValidationError) as exc:
        traceability_service.impact_of_blocked_batch(b_farine.id, apply=True, reason="   ")
    assert exc.value.code == "INVALID_BLOCK_REASON"


def test_depth_exceeded(app):
    farine = _rm("TRAC7-RM-FAR", "Farine")
    demiprev = _prod("TRAC7-P-DP", "DemiPrev")
    demi = _prod("TRAC7-P-DEMI", "Demi")
    final = _prod("TRAC7-P-FINAL", "Final")
    order1 = _order(demiprev.id)
    order2 = _order(demi.id)
    order3 = _order(final.id)
    b_farine = _material_batch(farine.id, "EXT-F7")
    b_dp = _finished_batch(demiprev.id, order1.id, "EXT-DP7")
    b_demi = _finished_batch(demi.id, order2.id, "EXT-D7")
    b_final = _finished_batch(final.id, order3.id, "EXT-FN7")
    _link(order1.id, b_farine.id, b_dp.id, farine.id, demiprev.id, 5, 10)
    _link(order2.id, b_dp.id, b_demi.id, demiprev.id, demi.id, 5, 10)
    _link(order3.id, b_demi.id, b_final.id, demi.id, final.id, 10, 8)

    with pytest.raises(ValidationError) as exc:
        traceability_service.upstream_trace(b_final.id, max_depth=1)
    assert exc.value.code == "TRACE_DEPTH_EXCEEDED"


def test_not_found(app):
    with pytest.raises(NotFoundError):
        traceability_service.upstream_trace(999999)
    with pytest.raises(NotFoundError):
        traceability_service.trace_by_order(999999)
