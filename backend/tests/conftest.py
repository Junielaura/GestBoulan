import os

import pytest

from app import create_app
from app.extensions import db
from app.services.seed_service import ensure_base_data

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://gestboulan:gestboulan@localhost:5434/gestboulan_test",
)


@pytest.fixture(scope="session")
def app():
    application = create_app("testing")
    application.config["SQLALCHEMY_DATABASE_URI"] = TEST_DATABASE_URL
    with application.app_context():
        db.drop_all()
        db.create_all()
        ensure_base_data()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture(autouse=True)
def _reset_db(app):
    """Reinitialise la base entre chaque test (isolation) sans recreer l'app."""
    with app.app_context():
        db.drop_all()
        db.create_all()
        ensure_base_data()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_headers(client):
    def _headers(username="admin"):
        demo = {
            "admin": "Admin@123456",
            "directeur": "Directeur@123456",
            "resp_prod": "Production@123456",
            "magasinier": "Magasinier@123456",
            "qualite": "Qualite@123456",
            "commercial": "Commercial@123456",
            "comptable": "Comptable@123456",
            "operateur": "Operateur@123456",
        }
        login = client.post(
            "/api/v1/auth/login",
            json={"identifier": username, "password": demo[username]},
        )
        assert login.status_code == 200
        token = login.get_json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _headers
