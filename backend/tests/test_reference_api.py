import pytest

from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def test_unauthenticated_denied(client):
    assert client.get("/api/v1/products").status_code == 401
    assert client.get("/api/v1/units").status_code == 401


def test_operator_has_product_read(client, auth_headers):
    resp = client.get("/api/v1/products", headers=auth_headers("operateur"))
    assert resp.status_code == 200


def test_operateur_denied_create_product(client, auth_headers):
    resp = client.post(
        "/api/v1/products",
        json={"reference": "P-XX", "label": "X", "unit_id": 1, "sale_price": 100},
        headers=auth_headers("operateur"),
    )
    assert resp.status_code == 403


def test_admin_full_crud(client, auth_headers):
    headers = auth_headers("admin")
    created = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-ADMIN-001", "label": "Test matière", "unit_id": 1, "purchase_price": 1500},
        headers=headers,
    )
    assert created.status_code == 201
    rid = created.get_json()["id"]
    got = client.get(f"/api/v1/raw-materials/{rid}", headers=headers)
    assert got.status_code == 200
    updated = client.put(
        f"/api/v1/raw-materials/{rid}",
        json={"label": "Test matière modifié"},
        headers=headers,
    )
    assert updated.status_code == 200
    deleted = client.delete(f"/api/v1/raw-materials/{rid}", headers=headers)
    assert deleted.status_code == 200
    deleted2 = client.get(f"/api/v1/raw-materials/{rid}", headers=headers)
    assert deleted2.status_code == 200
    assert deleted2.get_json()["is_active"] is False


def test_negative_price_rejected(client, auth_headers):
    resp = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-NEG", "label": "Négatif", "unit_id": 1, "purchase_price": -5},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_duplicate_reference_conflict(client, auth_headers):
    resp = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-FAR-001", "label": "Doublon", "unit_id": 1, "purchase_price": 100},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "DUPLICATE_RAW_MATERIAL"


def test_category_in_use_conflict(client, auth_headers):
    headers = auth_headers("admin")
    cats = client.get("/api/v1/product-categories", headers=headers).get_json()["items"]
    pains = next(c for c in cats if c["code"] == "PAINS")
    resp = client.delete(f"/api/v1/product-categories/{pains['id']}", headers=headers)
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "CATEGORY_IN_USE"


def test_list_units_pagination_and_filter(client, auth_headers):
    headers = auth_headers("magasinier")
    resp = client.get("/api/v1/units?page=1&limit=2", headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["page"] == 1 and body["limit"] == 2
    assert len(body["items"]) == 2 and body["total"] >= 4


def test_inactive_filter_and_reactivate(client, auth_headers):
    headers = auth_headers("magasinier")
    created = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-REACT", "label": "Réactiv", "unit_id": 1, "purchase_price": 100},
        headers=headers,
    ).get_json()
    rid = created["id"]
    client.delete(f"/api/v1/raw-materials/{rid}", headers=headers)
    active_off = client.get("/api/v1/raw-materials?is_active=false", headers=headers)
    assert any(i["id"] == rid for i in active_off.get_json()["items"])
    react = client.post(f"/api/v1/raw-materials/{rid}/reactivate", headers=headers)
    assert react.status_code == 200 and react.get_json()["is_active"] is True


def test_invalid_page_422(client, auth_headers):
    resp = client.get("/api/v1/units?page=abc", headers=auth_headers("magasinier"))
    assert resp.status_code == 422


def test_404_not_found(client, auth_headers):
    resp = client.get("/api/v1/raw-materials/999999", headers=auth_headers("admin"))
    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "RAW_MATERIAL_NOT_FOUND"


def test_unknown_route_returns_json_404(client):
    resp = client.get("/api/v1/ref-non-existant")
    assert resp.status_code == 404
    assert resp.get_json()["success"] is False