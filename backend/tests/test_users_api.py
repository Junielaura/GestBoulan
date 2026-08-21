"""Tests CRUD pour les utilisateurs et rôles."""
import pytest


@pytest.fixture
def user_payload():
    return {
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "MotDePasse123!",
        "full_name": "Utilisateur Test",
    }


class TestUserCRUD:
    def test_create_user_success(self, client, auth_headers, user_payload):
        headers = auth_headers("admin")
        resp = client.post("/api/v1/users", json=user_payload, headers=headers)
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["username"] == "testuser"
        assert data["is_active"] is True

    def test_list_users_contains_created(self, client, auth_headers, user_payload):
        headers = auth_headers("admin")
        client.post("/api/v1/users", json=user_payload, headers=headers)
        resp = client.get("/api/v1/users", headers=headers)
        assert resp.status_code == 200
        body = resp.get_json()
        users = body["items"] if isinstance(body, dict) else body
        assert any(u["username"] == "testuser" for u in users)

    def test_create_user_duplicate_username(self, client, auth_headers, user_payload):
        headers = auth_headers("admin")
        client.post("/api/v1/users", json=user_payload, headers=headers)
        dup = dict(user_payload, email="autre@example.com")
        resp = client.post("/api/v1/users", json=dup, headers=headers)
        assert resp.status_code == 409
        assert resp.get_json()["error"]["code"] == "DUPLICATE_USER"

    def test_create_user_permission_denied(self, client, auth_headers, user_payload):
        headers = auth_headers("operateur")
        resp = client.post("/api/v1/users", json=user_payload, headers=headers)
        assert resp.status_code == 403

    def test_deactivate_then_reactivate(self, client, auth_headers, user_payload):
        headers = auth_headers("admin")
        user_id = client.post("/api/v1/users", json=user_payload, headers=headers).get_json()["id"]

        deact = client.post(f"/api/v1/users/{user_id}/deactivate", headers=headers)
        assert deact.status_code == 200
        assert deact.get_json()["is_active"] is False

        react = client.post(f"/api/v1/users/{user_id}/activate", headers=headers)
        assert react.status_code == 200
        assert react.get_json()["is_active"] is True

    def test_update_user(self, client, auth_headers, user_payload):
        headers = auth_headers("admin")
        user_id = client.post("/api/v1/users", json=user_payload, headers=headers).get_json()["id"]

        resp = client.put(
            f"/api/v1/users/{user_id}",
            json={"full_name": "Nom Modifié"},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.get_json()["full_name"] == "Nom Modifié"


class TestRoles:
    def test_list_roles(self, client, auth_headers):
        headers = auth_headers("admin")
        resp = client.get("/api/v1/roles", headers=headers)
        assert resp.status_code == 200
        assert isinstance(resp.get_json(), list)

    def test_list_permissions(self, client, auth_headers):
        headers = auth_headers("admin")
        resp = client.get("/api/v1/roles/permissions", headers=headers)
        assert resp.status_code == 200
        assert isinstance(resp.get_json(), list)
