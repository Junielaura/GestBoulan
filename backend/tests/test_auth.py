import pytest

from app.extensions import db
from app.models.security import User
from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def test_login_success(client):
    resp = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["username"] == "admin"


def test_login_writes_audit_log(client, app):
    from app.models.audit import AuditLog

    client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    with app.app_context():
        entry = AuditLog.query.filter_by(action="login", module="auth").first()
        assert entry is not None
        assert entry.user_id is not None


def test_login_wrong_password(client):
    resp = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "wrong"})
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_inactive_account(client, app):
    with app.app_context():
        user = User.query.filter_by(username="admin").one()
        user.is_active = False
        db.session.commit()
    try:
        resp = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
        assert resp.status_code == 401
        assert resp.get_json()["error"]["code"] == "ACCOUNT_DISABLED"
    finally:
        with app.app_context():
            user = User.query.filter_by(username="admin").one()
            user.is_active = True
            db.session.commit()


def test_me_returns_permissions(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers("admin"))
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["username"] == "admin"
    assert "product.read" in body["permissions"]
    assert "ADMINISTRATEUR" in body["roles"]


def test_refresh_flow(client, app):
    login = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    refresh_token = login.get_json()["refresh_token"]
    resp = client.post("/api/v1/auth/refresh", headers={"Authorization": f"Bearer {refresh_token}"})
    assert resp.status_code == 200
    assert resp.get_json()["access_token"]


def test_logout_revokes_refresh(client):
    login = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    refresh_token = login.get_json()["refresh_token"]
    logout = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {refresh_token}"})
    assert logout.status_code == 200
    again = client.post("/api/v1/auth/refresh", headers={"Authorization": f"Bearer {refresh_token}"})
    assert again.status_code == 401


def test_change_password(client, auth_headers, app):
    headers = auth_headers("admin")
    resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Admin@123456", "new_password": "Nouveau!MotDePasse1"},
        headers=headers,
    )
    assert resp.status_code == 200
    login = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Nouveau!MotDePasse1"})
    assert login.status_code == 200
    # restaurer le mot de passe pour ne pas casser les tests suivants
    with app.app_context():
        from app.models.security import User

        user = User.query.filter_by(username="admin").one()
        user.set_password("Admin@123456")
        db.session.commit()


def test_change_password_invalid_returns_422(client, auth_headers):
    resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Admin@123456", "new_password": "short"},
        headers=auth_headers("admin"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_required(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_forgot_password_returns_token_for_existing_user(client):
    resp = client.post("/api/v1/auth/forgot-password", json={"email": "admin@gestboulan.local"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["message"]
    assert "reset_token" not in body, "Le token de réinitialisation ne doit pas être exposé par l'API"


def test_forgot_password_does_not_reveal_unknown_email(client):
    resp = client.post("/api/v1/auth/forgot-password", json={"email": "inconnu@gestboulan.local"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["message"]
    assert "reset_token" not in body


def test_reset_password_flow(client, app):
    from app.services import auth_service
    with app.app_context():
        token = auth_service.AuthService.request_password_reset("admin@gestboulan.local")
    assert token
    resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "Nouveau!MotDePasse1"},
    )
    assert resp.status_code == 200
    # le token est invalidé après usage
    again = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "Encore!MotDePasse1"},
    )
    assert again.status_code == 400
    assert again.get_json()["error"]["code"] == "INVALID_RESET_TOKEN"
    # connexion avec le nouveau mot de passe
    login = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Nouveau!MotDePasse1"})
    assert login.status_code == 200
    with app.app_context():
        user = User.query.filter_by(username="admin").one()
        user.set_password("Admin@123456")
        db.session.commit()


def test_reset_password_invalid_token(client):
    resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "mauvais-token", "new_password": "Nouveau!MotDePasse1"},
    )
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "INVALID_RESET_TOKEN"


def test_reset_password_weak_password_returns_422(client, app):
    from app.services import auth_service
    with app.app_context():
        token = auth_service.AuthService.request_password_reset("admin@gestboulan.local")
    assert token
    resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "short"},
    )
    assert resp.status_code == 422
