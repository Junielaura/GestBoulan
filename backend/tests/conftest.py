import os

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture(scope="session")
def app():
    os.environ.setdefault("APP_ENV", "testing")
    application = create_app("testing")
    with application.app_context():
        db.create_all()
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()
