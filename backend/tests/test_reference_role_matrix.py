import pytest

from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def test_read_is_readonly_for_commercial(client, auth_headers):
    headers = auth_headers("commercial")
    resp = client.get("/api/v1/products", headers=headers)
    assert resp.status_code == 200
    resp = client.post(
        "/api/v1/products",
        json={"reference": "P-NEW", "label": "X", "unit_id": 1, "sale_price": 100},
        headers=headers,
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "PERMISSION_DENIED"


def test_magasinier_can_create_raw_materials(client, auth_headers):
    headers = auth_headers("magasinier")
    unit = client.get("/api/v1/units?q=KG", headers=headers).get_json()["items"][0]
    resp = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-MAG-001", "label": "Test magasinier", "unit_id": unit["id"], "purchase_price": 500},
        headers=headers,
    )
    assert resp.status_code == 201


def test_directeur_has_product_read(client, auth_headers):
    headers = auth_headers("directeur")
    resp = client.get("/api/v1/products", headers=headers)
    assert resp.status_code == 200
    assert client.get("/api/v1/raw-materials", headers=headers).status_code == 200


def test_admin_list_all_products(client, auth_headers):
    headers = auth_headers("admin")
    resp = client.get("/api/v1/products", headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["total"] >= 7
    assert "items" in body