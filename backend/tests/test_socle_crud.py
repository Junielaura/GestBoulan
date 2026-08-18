import pytest

from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def _create_product(client, headers, reference="M-VER-001"):
    return client.post(
        "/api/v1/raw-materials",
        json={"reference": reference, "label": "Versionné", "unit_id": 1, "purchase_price": 100},
        headers=headers,
    )


def test_update_with_stale_version_conflict(client, auth_headers):
    headers = auth_headers("admin")
    created = _create_product(client, headers).get_json()
    rid = created["id"]
    assert created["version"] == 1

    resp = client.put(
        f"/api/v1/raw-materials/{rid}",
        json={"label": "Modif A", "version": 1},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.get_json()["version"] == 2

    stale = client.put(
        f"/api/v1/raw-materials/{rid}",
        json={"label": "Modif B", "version": 1},
        headers=headers,
    )
    assert stale.status_code == 409
    assert stale.get_json()["error"]["code"] == "STALE_VERSION"


def test_update_without_version_still_works(client, auth_headers):
    headers = auth_headers("admin")
    created = _create_product(client, headers, reference="M-VER-002").get_json()
    rid = created["id"]
    resp = client.put(
        f"/api/v1/raw-materials/{rid}",
        json={"label": "Sans version"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.get_json()["version"] == 2


def test_audit_endpoint_requires_permission(client, auth_headers):
    resp = client.get("/api/v1/audit", headers=auth_headers("operateur"))
    assert resp.status_code == 403


def test_audit_endpoint_lists_operations(client, auth_headers):
    headers = auth_headers("admin")
    _create_product(client, headers, reference="M-AUDIT-001")
    resp = client.get("/api/v1/audit?module=raw-materials", headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert "items" in body and "total" in body
    assert any(item["module"] == "raw-materials" for item in body["items"])
    assert any(item["action"] == "create" for item in body["items"])
    for item in body["items"]:
        assert "username" in item and "timestamp" in item
