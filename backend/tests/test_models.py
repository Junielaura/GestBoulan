from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.audit import AuditLog
from app.models.security import Permission, RefreshToken, Role, RoleCode, User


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
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_user_unique_email(db_session):
    db_session.add(User(username="u1", email="dup@example.com", password="MotDePasse!123"))
    db_session.commit()
    db_session.add(User(username="u2", email="dup@example.com", password="MotDePasse!123"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_user_has_permission_through_roles(db_session):
    perm = Permission(code="inventory.read", description="Lire")
    role = Role(code=RoleCode.MAGASINIER, name="Magasinier")
    role.permissions.append(perm)
    user = User(username="chain", email="chain@example.com", password="MotDePasse!123")
    user.roles.append(role)
    db_session.add(user)
    db_session.commit()
    assert user.has_permission("inventory.read") is True
    assert user.has_permission("inventory.write") is False


def test_refresh_token_generate_jti():
    jti = RefreshToken.generate_jti()
    assert isinstance(jti, str)
    assert jti
    assert all(c in "0123456789abcdef" for c in jti)


def test_refresh_token_unique_jti(db_session):
    user = User(username="jti_user", email="jti@example.com", password="MotDePasse!123")
    db_session.add(user)
    db_session.commit()
    expires_at = datetime.now(timezone.utc)
    db_session.add(RefreshToken(jti="same-jti", user_id=user.id, expires_at=expires_at))
    db_session.commit()
    db_session.add(RefreshToken(jti="same-jti", user_id=user.id, expires_at=expires_at))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_audit_log_jsonb_roundtrip(db_session):
    log = AuditLog(
        action="update",
        module="product",
        entity="product",
        entity_id="42",
        old_values={"name": "Pain", "price": {"value": 1.5, "currency": "EUR"}},
        new_values={"name": "Pain bio", "price": {"value": 2.0, "currency": "EUR"}},
    )
    db_session.add(log)
    db_session.commit()
    fetched = AuditLog.query.filter_by(id=log.id).one()
    assert fetched.old_values == {"name": "Pain", "price": {"value": 1.5, "currency": "EUR"}}
    assert fetched.new_values == {"name": "Pain bio", "price": {"value": 2.0, "currency": "EUR"}}


def test_role_permission_relation(db_session):
    perm = Permission(code="product.read", description="Lire")
    role = Role(code="MAGASINIER", name="Magasinier")
    role.permissions.append(perm)
    db_session.add(role)
    db_session.commit()
    assert role.permissions[0].code == "product.read"
    assert Role.query.filter(Role.code == "MAGASINIER").one().permissions[0].code == "product.read"
