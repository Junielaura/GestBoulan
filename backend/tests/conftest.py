import os

import pytest

from app import create_app


@pytest.fixture(scope="session")
def app():
    os.environ.setdefault("APP_ENV", "testing")
    application = create_app("testing")
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()
