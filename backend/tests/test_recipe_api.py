import itertools
import pytest
from decimal import Decimal

from app.extensions import db
from app.models.recipe import Recipe, RecipeVersion, RecipeVersionStatus
from app.models.reference import Product, RawMaterial
from app.services.seed_service import ensure_base_data


_SEQ = itertools.count(1)


def _ucode(prefix="R-API"):
    return f"{prefix}-{next(_SEQ)}"


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def _ids(app):
    with app.app_context():
        product = Product.query.filter_by(reference="P-PAIN-001").first()
        farine = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        sel = RawMaterial.query.filter_by(reference="M-SEL-001").first()
        levure = RawMaterial.query.filter_by(reference="M-LEV-001").first()
        return (
            product.id, product.reference,
            farine.id, farine.reference,
            sel.id, sel.reference,
            levure.id, levure.reference,
        )


def _make_recipe(client, app, headers, code=_ucode()):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    resp = client.post(
        "/api/v1/recipes",
        json={
            "code": code, "product_id": p_id, "label": "Pain API",
            "yield_qty": 100,
            "ingredients": [
                {"raw_material_id": f_id, "quantity": "25", "loss_pct": "5"},
                {"raw_material_id": s_id, "quantity": "0.3", "loss_pct": "0"},
                {"raw_material_id": l_id, "quantity": "0.5", "loss_pct": "0"},
            ],
        },
        headers=headers,
    )
    return resp


def test_recipes_require_auth(client):
    assert client.get("/api/v1/recipes").status_code == 401


def test_operator_read_only(client, auth_headers):
    resp = client.post(
        "/api/v1/recipes",
        json={"code": "R-OP-001", "product_id": 1, "yield_qty": 100, "ingredients": []},
        headers=auth_headers("operateur"),
    )
    assert resp.status_code == 403


def test_operator_can_list_recipes(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    create = _make_recipe(client, app, auth_headers("resp_prod"), code=_ucode())
    assert create.status_code == 201
    listed = client.get("/api/v1/recipes", headers=auth_headers("operateur"))
    assert listed.status_code == 200
    assert listed.get_json()["total"] >= 1


def test_create_recipe_crud_flow(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    code = _ucode()
    created = _make_recipe(client, app, auth_headers("resp_prod"), code=code)
    assert created.status_code == 201
    body = created.get_json()
    assert body["code"] == code
    rid = body["id"]
    assert body["current_version"] is None
    draft = body["draft_version"]
    assert draft["version"] == "1.0"
    assert len(draft["ingredients"]) == 3

    got = client.get(f"/api/v1/recipes/{rid}", headers=auth_headers("resp_prod"))
    assert got.status_code == 200

    publish = client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    assert publish.status_code == 200
    assert publish.get_json()["current_version"]["version"] == "1.0"

    listed = client.get("/api/v1/recipes", headers=auth_headers("resp_prod"))
    assert listed.status_code == 200


def test_create_recipe_duplicate_conflict(client, auth_headers, app):
    dup_code = _ucode()
    _make_recipe(client, app, auth_headers("resp_prod"), code=dup_code)
    again = _make_recipe(client, app, auth_headers("resp_prod"), code=dup_code)
    assert again.status_code == 409
    assert again.get_json()["error"]["code"] == "DUPLICATE_RECIPE_CODE"


def test_create_recipe_unknown_material_422(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    resp = client.post(
        "/api/v1/recipes",
        json={
            "code": "R-422-001", "product_id": p_id, "yield_qty": 100,
            "ingredients": [{"raw_material_id": 999999, "quantity": "1"}],
        },
        headers=auth_headers("resp_prod"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "UNKNOWN_RAW_MATERIAL"


def test_publish_then_version_then_republish(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    created = _make_recipe(client, app, auth_headers("resp_prod"), code=_ucode())
    rid = created.get_json()["id"]
    client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    version = client.post(f"/api/v1/recipes/{rid}/versions", headers=auth_headers("resp_prod"))
    assert version.status_code == 200
    assert version.get_json()["draft_version"]["version"] == "1.1"
    rep = client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    assert rep.status_code == 200
    assert rep.get_json()["current_version"]["version"] == "1.1"


def test_requirements_endpoint(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    created = _make_recipe(client, app, auth_headers("resp_prod"), code=_ucode())
    rid = created.get_json()["id"]
    client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    resp = client.post(
        f"/api/v1/recipes/{rid}/requirements",
        json={"target_qty": 100},
        headers=auth_headers("resp_prod"),
    )
    assert resp.status_code == 200
    needs = {n["reference"]: Decimal(str(n["quantity"])) for n in resp.get_json()["requirements"]}
    assert needs["M-FAR-001"] == Decimal("26.250")
    assert needs["M-SEL-001"] == Decimal("0.300")


def test_requirements_invalid_target_422(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    created = _make_recipe(client, app, auth_headers("resp_prod"), code=_ucode())
    rid = created.get_json()["id"]
    client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    resp = client.post(
        f"/api/v1/recipes/{rid}/requirements",
        json={"target_qty": 0},
        headers=auth_headers("resp_prod"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "INVALID_TARGET_QUANTITY"


def test_availability_endpoint(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    single = client.post(
        "/api/v1/recipes",
        json={
            "code": "R-AVA-API", "product_id": p_id, "label": "Pain API",
            "yield_qty": 100,
            "ingredients": [{"raw_material_id": f_id, "quantity": "25", "loss_pct": "0"}],
        },
        headers=auth_headers("resp_prod"),
    )
    rid = single.get_json()["id"]
    client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    with app.app_context():
        from app.services import stock_service
        from app.models.stock import StockBatch, StockMovement, StockMovementDirection, StockMovementType
        loc = stock_service.ensure_default_location()
        batch = StockBatch(material_id=f_id, location_id=loc.id, reference="API-FAR-200", received_at=db.func.now())
        db.session.add(batch)
        db.session.flush()
        db.session.add(StockMovement(batch_id=batch.id, direction=StockMovementDirection.IN, movement_type=StockMovementType.RECEIPT, quantity=Decimal("200")))
        db.session.commit()
    resp = client.post(
        f"/api/v1/recipes/{rid}/availability",
        json={"target_qty": 100},
        headers=auth_headers("resp_prod"),
    )
    assert resp.status_code == 200
    result = resp.get_json()
    assert result["ok"] is True
    farine_row = next(r for r in result["items"] if r["reference"] == "M-FAR-001")
    assert farine_row["status"] == "ok"


def test_update_recipe_creates_new_draft(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    created = _make_recipe(client, app, auth_headers("resp_prod"), code=_ucode())
    rid = created.get_json()["id"]
    client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    updated = client.put(
        f"/api/v1/recipes/{rid}",
        json={"label": "Pain modifié", "ingredients": [{"raw_material_id": f_id, "quantity": "30"}]},
        headers=auth_headers("resp_prod"),
    )
    assert updated.status_code == 200
    body = updated.get_json()
    assert body["label"] == "Pain modifié"
    assert body["current_version"]["version"] == "1.0"
    assert body["draft_version"]["version"] == "1.1"
    assert body["draft_version"]["ingredients"][0]["quantity"] == 30.0


def test_get_version_detail(client, auth_headers, app):
    p_id, p_ref, f_id, f_ref, s_id, s_ref, l_id, l_ref = _ids(app)
    created = _make_recipe(client, app, auth_headers("resp_prod"), code=_ucode())
    rid = created.get_json()["id"]
    client.post(f"/api/v1/recipes/{rid}/publish", headers=auth_headers("resp_prod"))
    version_id = created.get_json()["draft_version"]["id"]
    resp = client.get(f"/api/v1/recipes/{rid}/versions/{version_id}", headers=auth_headers("resp_prod"))
    assert resp.status_code == 200
    assert resp.get_json()["version"] == "1.0"


def test_recipe_not_found_404(client, auth_headers):
    resp = client.get("/api/v1/recipes/999999", headers=auth_headers("resp_prod"))
    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "RECIPE_NOT_FOUND"
