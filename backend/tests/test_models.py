import pytest

from app.extensions import db
from app.models.security import Permission, Role, RoleCode, User


@pytest.fixture()
def db_session(app):
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield db.session
        db.session.remove()
        db.drop_all()
        db.create_all()  # restaurer les tables pour les tests suivants


def test_user_creation_hashes_password(db_session):
    user = User(username="testuser", email="test@example.com", password="MotDePasse!123", full_name="Test User")
    db_session.add(user)
    db_session.commit()
    assert user.password_hash != "MotDePasse!123"
    assert user.check_password("MotDePasse!123") is True
    assert user.check_password("wrong") is False


def test_user_unique_username(db_session):
    db_session.add(User(username="dup", email="a@a.com", password="MotDePasse!123"))
    db_session.commit()
    db_session.add(User(username="dup", email="b@b.com", password="MotDePasse!123"))
    with pytest.raises(Exception):
        db_session.commit()


def test_role_permission_relation(db_session):
    perm = Permission(code="product.read", description="Lire")
    role = Role(code="MAGASINIER", name="Magasinier")
    role.permissions.append(perm)
    db_session.add(role)
    db_session.commit()
    assert role.permissions[0].code == "product.read"
    assert Role.query.filter(Role.code == "MAGASINIER").one().permissions[0].code == "product.read"
