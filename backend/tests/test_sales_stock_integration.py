import pytest
from decimal import Decimal

from app.extensions import db
from app.models.reference import Product, Unit
from app.models.stock import (
    StockBatch, StockMovement, StockMovementDirection, StockMovementType, StockLocation,
)
from app.models.sales import SalesOrderItem


def _login(client, username="commercial", password="Commercial@123456"):
    tok = client.post(
        "/api/v1/auth/login", json={"identifier": username, "password": password}
    ).get_json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture
def env(app, client):
    with app.app_context():
        unit = Unit.query.first()
        loc = StockLocation.query.first()
        prod = Product(
            reference="PTEST1", label="Produit Test", unit_id=unit.id,
            sale_price=Decimal("10"), stock_min=0, stock_alert=0,
            is_finished=True, is_active=True,
        )
        db.session.add(prod)
        db.session.commit()
        batch = StockBatch(
            reference="LTEST1", product_id=prod.id, location_id=loc.id,
            is_active=True, blocked=False,
        )
        db.session.add(batch)
        db.session.commit()
        db.session.add(StockMovement(
            batch_id=batch.id, direction=StockMovementDirection.IN,
            movement_type=StockMovementType.PRODUCTION_OUTPUT, quantity=Decimal("50"),
        ))
        db.session.commit()
        prod_id = prod.id
        batch_id = batch.id
    headers = _login(client)
    cust = client.post(
        "/api/v1/sales/customers", headers=headers,
        json={"code": "CUSTX1", "name": "Client X"},
    ).get_json()
    so = client.post(
        "/api/v1/sales/orders", headers=headers,
        json={"customer_id": cust["id"],
              "items": [{"product_id": prod_id, "quantity": 5, "unit_price": 10}]},
    ).get_json()
    return {
        "app": app, "client": client, "headers": headers,
        "product_id": prod_id, "batch_id": batch_id,
        "order_id": so["id"], "order_ref": so["reference"],
    }


def test_reserve_creates_reservation_movement(env):
    c, h, oid = env["client"], env["headers"], env["order_id"]
    assert c.post(f"/api/v1/sales/orders/{oid}/validate", headers=h).status_code == 200
    assert c.post(f"/api/v1/sales/orders/{oid}/reserve", headers=h).status_code == 200
    with env["app"].app_context():
        mv = StockMovement.query.filter_by(
            movement_type=StockMovementType.RESERVATION,
            direction=StockMovementDirection.OUT,
            reference=env["order_ref"],
        ).all()
        assert len(mv) == 1
        assert mv[0].quantity == Decimal("5")


def test_cancel_releases_reservation(env):
    c, h, oid = env["client"], env["headers"], env["order_id"]
    assert c.post(f"/api/v1/sales/orders/{oid}/validate", headers=h).status_code == 200
    assert c.post(f"/api/v1/sales/orders/{oid}/reserve", headers=h).status_code == 200
    assert c.post(f"/api/v1/sales/orders/{oid}/cancel", headers=h).status_code == 200
    with env["app"].app_context():
        out = StockMovement.query.filter_by(
            movement_type=StockMovementType.RESERVATION,
            direction=StockMovementDirection.OUT, reference=env["order_ref"],
        ).all()
        inn = StockMovement.query.filter_by(
            movement_type=StockMovementType.RESERVATION,
            direction=StockMovementDirection.IN, reference=env["order_ref"],
        ).all()
        assert len(out) == 1
        assert len(inn) == 1
        assert inn[0].quantity == Decimal("5")


def test_delivery_ship_creates_sale_movement_and_releases_reservation(env):
    c, h, oid = env["client"], env["headers"], env["order_id"]
    for step in ("validate", "reserve", "prepare", "ready", "ship"):
        assert c.post(f"/api/v1/sales/orders/{oid}/{step}", headers=h).status_code == 200
    so = c.get(f"/api/v1/sales/orders/{oid}", headers=h).get_json()
    so_item_id = so["items"][0]["id"]
    d = c.post("/api/v1/sales/deliveries", headers=h, json={
        "customer_id": so["customer_id"],
        "sales_order_id": oid,
        "items": [{"sales_order_item_id": so_item_id, "quantity": 5}],
    }).get_json()
    did = d["id"]
    assert c.post(f"/api/v1/sales/deliveries/{did}/prepare", headers=h).status_code == 200
    assert c.post(f"/api/v1/sales/deliveries/{did}/ship", headers=h).status_code == 200
    with env["app"].app_context():
        sale = StockMovement.query.filter_by(
            movement_type=StockMovementType.SALE,
            direction=StockMovementDirection.OUT, reference=d["reference"],
        ).all()
        assert len(sale) == 1
        assert sale[0].quantity == Decimal("5")
        released = StockMovement.query.filter_by(
            movement_type=StockMovementType.RESERVATION,
            direction=StockMovementDirection.IN, reference=env["order_ref"],
        ).all()
        assert len(released) == 1
