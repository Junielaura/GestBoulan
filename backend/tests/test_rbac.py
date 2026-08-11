import pytest

from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def test_unauthenticated_access_denied(client):
    resp = client.get("/api/v1/users")
    assert resp.status_code == 401


def test_operator_cannot_list_users(client, auth_headers):
    resp = client.get("/api/v1/users", headers=auth_headers("operateur"))
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "PERMISSION_DENIED"


def test_admin_can_list_users(client, auth_headers):
    resp = client.get("/api/v1/users", headers=auth_headers("admin"))
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["total"] >= 8
    assert "items" in body


def test_admin_create_and_assign_user(client, auth_headers):
    headers = auth_headers("admin")
    resp = client.post(
        "/api/v1/users",
        json={
            "username": "nouvelutilisateur",
            "email": "nouv@gestboulan.local",
            "password": "MotDePasse!1",
            "full_name": "Nouvel",
            "role_codes": ["MAGASINIER"],
        },
        headers=headers,
    )
    assert resp.status_code == 201
    user_id = resp.get_json()["id"]
    roles = client.post(
        f"/api/v1/users/{user_id}/roles",
        json={"role_codes": ["COMMERCIAL"]},
        headers=headers,
    )
    assert roles.status_code == 200
    assert "COMMERCIAL" in roles.get_json()["roles"]


def test_duplicate_username_conflict(client, auth_headers):
    resp = client.post(
        "/api/v1/users",
        json={"username": "admin", "email": "autre@gestboulan.local", "password": "MotDePasse!1"},
        headers=auth_headers("admin"),
    )
    assert resp.status_code == 409


def test_idor_other_user_denied(client, auth_headers):
    # le magasinier ne peut pas lire la fiche d'un autre utilisateur (user.read absent)
    resp = client.get("/api/v1/users/1", headers=auth_headers("magasinier"))
    assert resp.status_code == 403


def test_roles_and_permissions_listing(client, auth_headers):
    headers = auth_headers("admin")
    roles = client.get("/api/v1/roles", headers=headers)
    assert roles.status_code == 200
    assert len(roles.get_json()) == 8
    perms = client.get("/api/v1/roles/permissions", headers=headers)
    assert perms.status_code == 200
    assert "product.read" in [p["code"] for p in perms.get_json()]
