# Jalon 1 — Socle backend + Authentification + RBAC — Plan d'implémentation

> **Pour les agents d'exécution :** SUBSKILL REQUISE : utiliser superpowers:subagent-driven-development (recommandé) ou superpowers:executing-plans pour implémenter ce plan tâche par tâche. Les étapes utilisent la syntaxe à cocher (`- [ ]`).

**Objectif :** Construire le socle du backend GestBoulan (Flask, couches config/extensions/erreurs, connexion PostgreSQL) et livrer une authentification JWT complète (login, refresh, logout, changement de mot de passe, profil) avec RBAC granulaire (8 rôles, permissions `module.action` contrôlées côté backend), journal d'audit et modèle de notification. Résultat testé, migré, dockerisé.

**Architecture :** Monorepo `GestBoulan/` ; backend Flask application-factory en couches strictes `routes → services → models`, extension `app/extensions` (db, migrate, jwt, cors, limiter), erreurs homogènes `{success, error:{code, message, details}}`, permissions centralisées dans `app/permissions`, tests pytest sur base PostgreSQL dédiée.

**Stack :** Python 3.13, Flask 3, Flask-SQLAlchemy, Flask-Migrate (Alembic), PostgreSQL, Flask-JWT-Extended, Flask-Limiter, Flask-Cors, marshmallow, pytest, Docker Compose (postgres + redis + backend).

## Contraintes globales

- Interface et messages d'erreur **en français**.
- Secrets jamais dans le code : via variables d'environnement (`.env`), `.env.example` fourni.
- Toute opération critique est journalisée dans `AuditLog` (utilisateur, action, module, entité, id, anciennes/nouvelles valeurs, IP, user-agent).
- Validation serveur systématique ; règles métier dans les services ; transactions pour les opérations composées.
- Devise par défaut FCFA (XAF) ; montants en `NUMERIC` (minor units).
- Pas de librairie inutile ; toute dépendance doit être documentée dans `docs/ARCHITECTURE.md`.
- Tests sur PostgreSQL dédié (`gestboulan_test`) ; les tests d'intégration exigent `docker compose up -d postgres redis` (ou une PostgreSQL locale).

---
## Structure de fichiers du jalon

```
backend/
├── requirements.txt
├── run.py
├── .env.example
├── Dockerfile
├── app/
│   ├── __init__.py            # create_app (factory)
│   ├── config/config.py       # configs dev/test/prod
│   ├── extensions/__init__.py # db, migrate, jwt, cors, limiter, redis
│   ├── errors/
│   │   ├── exceptions.py      # AppError + sous-classes
│   │   └── handlers.py        # register_error_handlers
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py            # TimestampMixin
│   │   ├── security.py        # User, Role, Permission, UserRole, RolePermission, RefreshToken
│   │   ├── audit.py           # AuditLog
│   │   └── notification.py    # Notification
│   ├── permissions/
│   │   ├── __init__.py
│   │   ├── permissions.py     # registre PERMISSION_DEFINITIONS + ROLE_DEFAULT_PERMISSIONS
│   │   └── rbac.py            # require_permission, get_current_user, user_has_permission
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── auth.py            # LoginSchema, ChangePasswordSchema, UserSchema...
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   └── seed_service.py    # ensure_base_data() (permissions+rôles+admin démo)
│   ├── routes/
│   │   ├── __init__.py        # register_blueprints
│   │   ├── health.py
│   │   ├── auth.py
│   │   ├── users.py
│   │   └── roles.py
│   └── utils/
│       ├── __init__.py
│       └── audit.py           # audit(...) helper
├── migrations/                # généré par flask db init/migrate
└── tests/
    ├── conftest.py
    ├── test_health.py
    ├── test_auth.py
    └── test_rbac.py
docker-compose.yml
.env.example                 (racine, version minimale pour le jalon)
docs/ARCHITECTURE.md
README.md
```

---

## Task 1 : Squelette backend, config, extensions, erreurs, health

**Fichiers :**
- Créer : `backend/requirements.txt`
- Créer : `backend/run.py`
- Créer : `backend/.env.example`
- Créer : `backend/app/__init__.py`
- Créer : `backend/app/config/config.py`
- Créer : `backend/app/extensions/__init__.py`
- Créer : `backend/app/errors/exceptions.py`
- Créer : `backend/app/errors/handlers.py`
- Créer : `backend/app/routes/__init__.py`
- Créer : `backend/app/routes/health.py`
- Tester : `backend/tests/test_health.py`
- Créer : `backend/tests/conftest.py` (version minimale, complétée en Task 6)

**Interfaces :**
- Produit : `create_app(config_name: str | None) -> Flask` — fabrique l'application ; `GET /health` → `200 {"status":"ok"}` ; `GET /ready` → vérifie la connexion DB, `200 {"status":"ready"}`.
- Consomme : néant (premier jalon).

- [ ] **Étape 1 : Écrire le test qui échoue**

`backend/tests/test_health.py` :
```python
import pytest


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_ready_endpoint(client):
    resp = client.get("/ready")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ready"
```

- [ ] **Étape 2 : Vérifier que le test échoue**

Lancer : `cd backend && python -m pytest tests/test_health.py -v`
Attendu : échec `ModuleNotFoundError` (pas de `conftest.py`/`create_app`).

- [ ] **Étape 3 : Écrire le squelette minimal**

`backend/requirements.txt` :
```
Flask==3.0.3
Flask-SQLAlchemy==3.1.1
Flask-Migrate==4.0.7
Flask-Cors==4.0.1
Flask-JWT-Extended==4.6.0
Flask-Limiter==3.5.3
SQLAlchemy==2.0.30
psycopg2-binary==2.9.9
marshmallow==3.21.3
python-dotenv==1.0.1
celery==5.4.0
redis==5.0.8
flasgger==0.9.7.1
pytest==8.3.2
pytest-cov==5.0.0
coverage==7.6.1
```

`backend/run.py` :
```python
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=app.config.get("DEBUG", False))
```

`backend/.env.example` :
```
APP_ENV=development
SECRET_KEY=change-me
JWT_SECRET_KEY=change-me
DATABASE_URL=postgresql://gestboulan:gestboulan@localhost:5432/gestboulan
TEST_DATABASE_URL=postgresql://gestboulan:gestboulan@localhost:5432/gestboulan_test
REDIS_URL=redis://localhost:6379/0
CORS_ORIGINS=http://localhost:3000
RATELIMIT_DEFAULT=120 per minute
```

`backend/app/config/config.py` :
```python
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    APP_ENV = os.getenv("APP_ENV", "development")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
    JWT_TOKEN_LOCATION = ["headers"]
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")]
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_DEFAULT = os.getenv("RATELIMIT_DEFAULT", "120 per minute")
    SWAGGER = {"title": "GestBoulan API", "version": "1.0.0", "openapi": "3.0.0"}


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "postgresql://gestboulan:gestboulan@localhost:5432/gestboulan"
    )


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL", "postgresql://gestboulan:gestboulan@localhost:5432/gestboulan_test"
    )
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-secret"
    RATELIMIT_ENABLED = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    if not os.getenv("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY obligatoire en production")
    if not os.getenv("DATABASE_URL"):
        raise RuntimeError("DATABASE_URL obligatoire en production")


configs = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
```

`backend/app/extensions/__init__.py` :
```python
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from redis import Redis

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cors = CORS()
limiter = Limiter(key_func=get_remote_address)
redis_client = Redis
```

`backend/app/errors/exceptions.py` :
```python
class AppError(Exception):
    status_code = 500
    code = "INTERNAL_ERROR"

    def __init__(self, message, code=None, status_code=None, details=None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details or {}


class BadRequestError(AppError):
    status_code = 400
    code = "BAD_REQUEST"


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"


class ValidationError(AppError):
    status_code = 422
    code = "VALIDATION_ERROR"
```

`backend/app/errors/handlers.py` :
```python
from flask import jsonify
from werkzeug.exceptions import HTTPException

from app.errors.exceptions import AppError


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        return (
            jsonify(
                {"success": False, "error": {"code": e.code, "message": e.message, "details": e.details}}
            ),
            e.status_code,
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return (
            jsonify(
                {
                    "success": False,
                    "error": {
                        "code": e.name.upper().replace(" ", "_"),
                        "message": e.description,
                        "details": {},
                    },
                }
            ),
            e.code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        app.logger.exception("Erreur non gérée")
        return (
            jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "Une erreur interne est survenue.",
                        "details": {},
                    },
                }
            ),
            500,
        )
```

`backend/app/routes/__init__.py` :
```python
from flask import Blueprint

from app.routes.health import bp as health_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    api_v1.register_blueprint(health_bp)
    app.register_blueprint(api_v1)
```

`backend/app/routes/health.py` :
```python
from flask import Blueprint, current_app, jsonify

from app.extensions import db

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@bp.get("/ready")
def ready():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"status": "ready"}), 200
    except Exception:
        current_app.logger.exception("DB indisponible")
        return jsonify({"status": "unavailable"}), 503
```

`backend/app/__init__.py` :
```python
import os

from flask import Flask

from app.config.config import configs
from app.errors.handlers import register_error_handlers
from app.extensions import cors, db, jwt, limiter, migrate
from app.routes import register_blueprints


def create_app(config_name=None):
    config_name = config_name or os.getenv("APP_ENV", "default")
    app = Flask(__name__)
    app.config.from_object(configs[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    limiter.init_app(app)

    register_error_handlers(app)
    register_blueprints(app)
    return app
```

- [ ] **Étape 4 : Installer les dépendances**

Lancer : `cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
Attendu : installation sans erreur.

- [ ] **Étape 5 : Écrire le conftest minimal**

`backend/tests/conftest.py` :
```python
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
```

- [ ] **Étape 6 : Vérifier que le test passe**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_health.py -v`
Attendu : 2 tests PASS (l'app est créée, `/ready` échoue côté DB → renvoie 503 ? **non** : `db.text("SELECT 1")` échoue car pas de DB → 503, le test `test_ready_endpoint` exige 200).

> Ajustement TDD : pour passer sans DB, remplacer temporairement l'implémentation de `ready()` par un retour direct, OU exiger que la DB soit démarrée. **Décision retenue** : la DB fait partie de l'environnement ; démarrer PostgreSQL (voir Task 7) puis lancer les tests. Si la DB est absente, `test_ready_endpoint` échoue de façon explicite (503) — comportement attendu. Pour cette étape, lancer le test **après** `docker compose up -d postgres` (Task 7) ou créer manuellement la base.

Commandes pour créer la base localement si besoin :
```bash
docker compose up -d postgres
docker compose exec postgres psql -U gestboulan -c "SELECT 1"
```

- [ ] **Étape 7 : Commit**

```bash
git add backend docker-compose.yml .env.example
git commit -m "feat(backend): socle Flask, config, extensions, erreurs, health"
```
*(docker-compose.yml est créé en Task 7 ; adapter le `git add` si non encore présent.)*

---

## Task 2 : Modèles de sécurité + audit + notification, migration initiale

**Fichiers :**
- Créer : `backend/app/models/base.py`
- Créer : `backend/app/models/security.py`
- Créer : `backend/app/models/audit.py`
- Créer : `backend/app/models/notification.py`
- Modifier : `backend/app/models/__init__.py`
- Créer : migration Alembic initiale (`flask db init`, `flask db migrate -m "initial"`, `flask db upgrade`)

**Interfaces :**
- Produit : modèle `User` (id, username unique, email unique, password_hash, full_name, is_active, last_login_at, relations `roles`), modèle `Role` (code unique, name, description, relation `permissions` many-to-many via `RolePermission`), modèle `Permission` (code unique, description), `UserRole` (user_id, role_id), `RefreshToken` (id, jti unique, user_id, expires_at, revoked, created_at), `AuditLog` (user_id nullable, action, module, entity, entity_id, old_values JSONB, new_values JSONB, timestamp, ip_address, user_agent), `Notification` (user_id, title, message, type, read, link, created_at).
- `User.roles` : liste de `Role` (relation). `User.has_permission(code)` défini en Task 5.

- [ ] **Étape 1 : Écrire les tests qui échouent**

`backend/tests/test_models.py` :
```python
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
```

> Note : `RoleCode` est un `Enum(str)` dont les valeurs sont les codes des 8 rôles (voir Étape 3). `User.check_password` et le hashage sont implémentés dans le modèle (Étape 3).

- [ ] **Étape 2 : Vérifier que les tests échouent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_models.py -v`
Attendu : échec import (modèles absents) ou erreur DB (base de test absente). **Prérequis** : base `gestboulan_test` créée (Task 7).

- [ ] **Étape 3 : Implémenter les modèles**

`backend/app/models/base.py` :
```python
from datetime import datetime, timezone

from app.extensions import db


class TimestampMixin:
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
```

`backend/app/models/security.py` :
```python
import enum
from datetime import datetime, timezone
from uuid import uuid4

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models.base import TimestampMixin


class RoleCode(str, enum.Enum):
    ADMINISTRATEUR = "ADMINISTRATEUR"
    DIRECTEUR = "DIRECTEUR"
    RESPONSABLE_PRODUCTION = "RESPONSABLE_PRODUCTION"
    MAGASINIER = "MAGASINIER"
    RESPONSABLE_QUALITE = "RESPONSABLE_QUALITE"
    COMMERCIAL = "COMMERCIAL"
    COMPTABLE = "COMPTABLE"
    OPERATEUR = "OPERATEUR"


user_roles = db.Table(
    "user_roles",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    db.Column("created_at", db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)),
)

role_permissions = db.Table(
    "role_permissions",
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    db.Column("permission_id", db.Integer, db.ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)


class User(TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=False, default="")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    last_login_at = db.Column(db.DateTime(timezone=True))
    roles = db.relationship("Role", secondary=user_roles, backref="users", lazy="selectin")

    def __init__(self, *args, **kwargs):
        password = kwargs.pop("password", None)
        super().__init__(*args, **kwargs)
        if password:
            self.password_hash = generate_password_hash(password)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def role_codes(self):
        return [r.code for r in self.roles]

    def has_permission(self, permission_code):
        return any(r.has_permission(permission_code) for r in self.roles)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "is_active": self.is_active,
            "roles": [r.code for r in self.roles],
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Role(TimestampMixin, db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    permissions = db.relationship("Permission", secondary=role_permissions, lazy="selectin")

    def has_permission(self, permission_code):
        return any(p.code == permission_code for p in self.permissions)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "permissions": [p.code for p in self.permissions],
        }


class Permission(TimestampMixin, db.Model):
    __tablename__ = "permissions"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.String(255), nullable=False, default="")

    def to_dict(self):
        return {"id": self.id, "code": self.code, "description": self.description}


class RefreshToken(db.Model):
    __tablename__ = "refresh_tokens"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    revoked = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    @staticmethod
    def generate_jti():
        return uuid4().hex
```

`backend/app/models/audit.py` :
```python
from datetime import datetime, timezone

from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db
from app.models.base import TimestampMixin


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = db.Column(db.String(100), nullable=False)
    module = db.Column(db.String(100), nullable=False)
    entity = db.Column(db.String(100), nullable=False)
    entity_id = db.Column(db.String(50), nullable=True)
    old_values = db.Column(JSONB)
    new_values = db.Column(JSONB)
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(db.String(512))
```

`backend/app/models/notification.py` :
```python
from datetime import datetime, timezone

from app.extensions import db
from app.models.base import TimestampMixin


class Notification(TimestampMixin, db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False, default="")
    type = db.Column(db.String(50), nullable=False, default="INFO")  # INFO, WARNING, SUCCESS, DANGER
    read = db.Column(db.Boolean, nullable=False, default=False)
    link = db.Column(db.String(255))

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "type": self.type,
            "read": self.read,
            "link": self.link,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
```

`backend/app/models/__init__.py` :
```python
from app.models.audit import AuditLog
from app.models.notification import Notification
from app.models.security import Permission, RefreshToken, Role, RoleCode, User

__all__ = ["AuditLog", "Notification", "Permission", "RefreshToken", "Role", "RoleCode", "User"]
```

- [ ] **Étape 4 : Générer la migration initiale**

Lancer :
```bash
cd backend && source .venv/bin/activate
export FLASK_APP=run.py
flask db init
flask db migrate -m "initial models"
flask db upgrade
```
Attendu : dossier `migrations/` créé, tables `users, roles, permissions, user_roles, role_permissions, refresh_tokens, audit_logs, notifications` créées dans la base de développement.

> Si `flask` n'est pas dans le PATH du venv, utiliser `python -m flask`. La base de développement doit exister (Task 7).

- [ ] **Étape 5 : Vérifier que les tests passent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_models.py -v`
Attendu : 3 tests PASS.

- [ ] **Étape 6 : Commit**

```bash
git add backend/app/models backend/tests/test_models.py
git commit -m "feat(backend): modèles sécurité, audit, notification + migration initiale"
```

---

## Task 3 : Registre des permissions et données de base (seed)

**Fichiers :**
- Créer : `backend/app/permissions/permissions.py`
- Créer : `backend/app/permissions/__init__.py`
- Créer : `backend/app/services/seed_service.py`
- Tester : `backend/tests/test_seed.py`

**Interfaces :**
- Produit : dict `PERMISSION_DEFINITIONS` (code → description), dict `ROLE_DEFAULT_PERMISSIONS` (code rôle → ensemble de codes permissions), fonction `ensure_base_data() -> None` (idempotente, crée permissions + rôles + admin démo si absents).
- Consomme : `Role`, `Permission`, `RoleCode` (Task 2).

- [ ] **Étape 1 : Écrire le test qui échoue**

`backend/tests/test_seed.py` :
```python
from app.extensions import db
from app.models.security import Permission, Role, User
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS
from app.services.seed_service import ensure_base_data


def test_ensure_base_data_creates_permissions_roles_and_admin(app):
    with app.app_context():
        ensure_base_data()
        assert Permission.query.count() == len(PERMISSION_DEFINITIONS)
        assert Role.query.count() == len(ROLE_DEFAULT_PERMISSIONS)
        admin = User.query.filter_by(username="admin").first()
        assert admin is not None
        assert "ADMINISTRATEUR" in admin.role_codes
        assert admin.has_permission("product.read")


def test_ensure_base_data_is_idempotent(app):
    with app.app_context():
        ensure_base_data()
        ensure_base_data()
        assert Permission.query.count() == len(PERMISSION_DEFINITIONS)
        assert Role.query.count() == len(ROLE_DEFAULT_PERMISSIONS)
        assert User.query.filter_by(username="admin").count() == 1
```

- [ ] **Étape 2 : Vérifier que le test échoue**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_seed.py -v`
Attendu : échec import (`app.permissions.permissions` absent).

- [ ] **Étape 3 : Implémenter le registre et le seed**

`backend/app/permissions/permissions.py` :
```python
PERMISSION_DEFINITIONS = {
    # Administration
    "user.read": "Voir les utilisateurs",
    "user.create": "Créer un utilisateur",
    "user.update": "Modifier un utilisateur",
    "user.deactivate": "Activer/désactiver un utilisateur",
    "role.read": "Voir les rôles",
    "role.create": "Créer un rôle",
    "role.update": "Modifier un rôle",
    "audit.read": "Voir le journal d'audit",
    "settings.update": "Modifier les paramètres",
    # Produits
    "product.read": "Voir les produits",
    "product.create": "Créer un produit",
    "product.update": "Modifier un produit",
    "product.delete": "Archiver un produit",
    # Matières premières
    "raw_material.read": "Voir les matières premières",
    "raw_material.create": "Créer une matière première",
    "raw_material.update": "Modifier une matière première",
    "raw_material.delete": "Archiver une matière première",
    # Fournisseurs
    "supplier.read": "Voir les fournisseurs",
    "supplier.create": "Créer un fournisseur",
    "supplier.update": "Modifier un fournisseur",
    # Clients
    "customer.read": "Voir les clients",
    "customer.create": "Créer un client",
    "customer.update": "Modifier un client",
    # Stock
    "stock.read": "Voir le stock",
    "stock.adjust": "Ajuster le stock",
    "stock.movement": "Enregistrer un mouvement",
    "stock.inventory": "Réaliser un inventaire",
    # Recettes
    "recipe.read": "Voir les recettes",
    "recipe.create": "Créer une recette",
    "recipe.update": "Modifier une recette",
    "recipe.version": "Versionner une recette",
    # Achats
    "purchase.read": "Voir les achats",
    "purchase.create": "Créer une commande d'achat",
    "purchase.update": "Modifier une commande d'achat",
    "purchase.validate": "Valider une commande d'achat",
    "receipt.read": "Voir les réceptions",
    "receipt.create": "Enregistrer une réception",
    # Production
    "production.read": "Voir la production",
    "production.create": "Créer un ordre de fabrication",
    "production.update": "Modifier un ordre de fabrication",
    "production.start": "Démarrer une production",
    "production.complete": "Terminer une production",
    "production.cancel": "Annuler une production",
    # Qualité
    "quality.read": "Voir le contrôle qualité",
    "quality.create": "Créer un contrôle qualité",
    "quality.update": "Mettre à jour un contrôle qualité",
    "quality.block": "Bloquer/libérer un lot",
    # Ventes
    "sales.read": "Voir les commandes clients",
    "sales.create": "Créer une commande client",
    "sales.update": "Modifier une commande client",
    "sales.validate": "Valider une commande client",
    "delivery.read": "Voir les livraisons",
    "delivery.create": "Créer une livraison",
    # Facturation & paiements
    "invoice.read": "Voir les factures",
    "invoice.create": "Créer une facture",
    "invoice.issue": "Émettre une facture",
    "payment.read": "Voir les paiements",
    "payment.create": "Enregistrer un paiement",
    "expense.read": "Voir les dépenses",
    "expense.create": "Enregistrer une dépense",
    # Comptabilité
    "accounting.read": "Voir la comptabilité",
    "accounting.create": "Créer une écriture comptable",
    "accounting.validate": "Valider une écriture comptable",
    "accounting.close_period": "Clôturer une période comptable",
    # Reporting
    "report.read": "Voir les rapports",
    "dashboard.read": "Voir les tableaux de bord",
    "notification.read": "Voir les notifications",
}

READ_ALL = {
    "user.read", "role.read", "product.read", "raw_material.read", "supplier.read",
    "customer.read", "stock.read", "recipe.read", "purchase.read", "receipt.read",
    "production.read", "quality.read", "sales.read", "delivery.read", "invoice.read",
    "payment.read", "expense.read", "accounting.read", "report.read", "dashboard.read",
    "notification.read", "audit.read",
}

ROLE_DEFAULT_PERMISSIONS = {
    "ADMINISTRATEUR": set(PERMISSION_DEFINITIONS.keys()),
    "DIRECTEUR": READ_ALL | {
        "purchase.validate", "invoice.issue", "quality.block", "accounting.validate",
        "accounting.close_period",
    },
    "RESPONSABLE_PRODUCTION": {
        "product.read", "raw_material.read", "recipe.read", "recipe.create",
        "recipe.update", "recipe.version", "stock.read", "purchase.read", "receipt.read",
        "production.read", "production.create", "production.update",
        "production.start", "production.complete", "production.cancel",
        "quality.read", "quality.create", "quality.update",
        "report.read", "dashboard.read", "notification.read",
    },
    "MAGASINIER": {
        "product.read", "raw_material.read", "raw_material.create",
        "raw_material.update", "supplier.read", "supplier.create", "supplier.update",
        "stock.read", "stock.adjust", "stock.movement", "stock.inventory",
        "purchase.read", "receipt.read", "receipt.create",
        "production.read", "dashboard.read", "notification.read",
    },
    "RESPONSABLE_QUALITE": {
        "product.read", "raw_material.read", "stock.read", "production.read",
        "quality.read", "quality.create", "quality.update", "quality.block",
        "report.read", "dashboard.read", "notification.read",
    },
    "COMMERCIAL": {
        "product.read", "customer.read", "customer.create", "customer.update",
        "sales.read", "sales.create", "sales.update", "sales.validate",
        "delivery.read", "delivery.create", "invoice.read",
        "stock.read", "report.read", "dashboard.read", "notification.read",
    },
    "COMPTABLE": {
        "product.read", "customer.read", "supplier.read", "invoice.read",
        "invoice.create", "invoice.issue", "payment.read", "payment.create",
        "expense.read", "expense.create", "accounting.read", "accounting.create",
        "accounting.validate", "accounting.close_period", "report.read",
        "dashboard.read", "notification.read",
    },
    "OPERATEUR": {
        "product.read", "raw_material.read", "stock.read", "production.read",
        "quality.read", "notification.read",
    },
}
```

`backend/app/permissions/__init__.py` :
```python
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS

__all__ = ["PERMISSION_DEFINITIONS", "ROLE_DEFAULT_PERMISSIONS"]
```

`backend/app/services/seed_service.py` :
```python
from app.extensions import db
from app.models.security import Permission, Role, RoleCode, User
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS

DEMO_USERS = [
    {"username": "admin", "email": "admin@gestboulan.local", "password": "Admin@123456",
     "full_name": "Administrateur", "roles": [RoleCode.ADMINISTRATEUR]},
    {"username": "directeur", "email": "directeur@gestboulan.local", "password": "Directeur@123456",
     "full_name": "Directeur", "roles": [RoleCode.DIRECTEUR]},
    {"username": "resp_prod", "email": "production@gestboulan.local", "password": "Production@123456",
     "full_name": "Responsable production", "roles": [RoleCode.RESPONSABLE_PRODUCTION]},
    {"username": "magasinier", "email": "magasinier@gestboulan.local", "password": "Magasinier@123456",
     "full_name": "Magasinier", "roles": [RoleCode.MAGASINIER]},
    {"username": "qualite", "email": "qualite@gestboulan.local", "password": "Qualite@123456",
     "full_name": "Responsable qualité", "roles": [RoleCode.RESPONSABLE_QUALITE]},
    {"username": "commercial", "email": "commercial@gestboulan.local", "password": "Commercial@123456",
     "full_name": "Commercial", "roles": [RoleCode.COMMERCIAL]},
    {"username": "comptable", "email": "comptable@gestboulan.local", "password": "Comptable@123456",
     "full_name": "Comptable", "roles": [RoleCode.COMPTABLE]},
    {"username": "operateur", "email": "operateur@gestboulan.local", "password": "Operateur@123456",
     "full_name": "Opérateur", "roles": [RoleCode.OPERATEUR]},
]


def ensure_base_data():
    """Crée idempotemment permissions, rôles et comptes de démonstration."""
    for code, description in PERMISSION_DEFINITIONS.items():
        if not Permission.query.filter_by(code=code).first():
            db.session.add(Permission(code=code, description=description))

    for role_code, perms in ROLE_DEFAULT_PERMISSIONS.items():
        role = Role.query.filter_by(code=role_code).first()
        if not role:
            role = Role(code=role_code, name=_role_name(role_code))
            db.session.add(role)
        role.permissions = [
            p for p in Permission.query.filter(Permission.code.in_(perms)).all()
        ]

    for demo in DEMO_USERS:
        user = User.query.filter_by(username=demo["username"]).first()
        if not user:
            user = User(
                username=demo["username"],
                email=demo["email"],
                password=demo["password"],
                full_name=demo["full_name"],
            )
            db.session.add(user)
        roles = [Role.query.filter_by(code=r.value).one() for r in demo["roles"]]
        user.roles = roles

    db.session.commit()


def _role_name(role_code):
    return {
        "ADMINISTRATEUR": "Administrateur",
        "DIRECTEUR": "Directeur",
        "RESPONSABLE_PRODUCTION": "Responsable production",
        "MAGASINIER": "Magasinier",
        "RESPONSABLE_QUALITE": "Responsable qualité",
        "COMMERCIAL": "Commercial",
        "COMPTABLE": "Comptable",
        "OPERATEUR": "Opérateur",
    }.get(role_code, role_code)
```

- [ ] **Étape 4 : Vérifier que les tests passent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_seed.py -v`
Attendu : 2 tests PASS.

- [ ] **Étape 5 : Commit**

```bash
git add backend/app/permissions backend/app/services/seed_service.py backend/tests/test_seed.py
git commit -m "feat(backend): registre de permissions, rôles par défaut, seed données de base"
```

---

## Task 4 : Authentification (login, refresh, logout, changement de mot de passe, profil)

**Fichiers :**
- Créer : `backend/app/utils/audit.py`
- Créer : `backend/app/schemas/auth.py`
- Créer : `backend/app/services/auth_service.py`
- Créer : `backend/app/routes/auth.py`
- Modifier : `backend/app/routes/__init__.py` (enregistrer `auth_bp`)
- Modifier : `backend/tests/conftest.py` (fixtures `db`, `seed`, `auth_headers`, `demo_admin`)
- Tester : `backend/tests/test_auth.py`

**Interfaces :**
- Produit :
  - `POST /api/v1/auth/login` `{identifier, password}` → `200 {access_token, refresh_token, token_type, expires_in, user:{...}}` ; erreurs 401 `INVALID_CREDENTIALS` / `ACCOUNT_DISABLED`.
  - `POST /api/v1/auth/refresh` (Bearer refresh) → `200 {access_token, token_type, expires_in}` ; 401 `INVALID_REFRESH_TOKEN`.
  - `POST /api/v1/auth/logout` (Bearer refresh) → `200 {message:"Déconnecté."}` (révoque le refresh).
  - `POST /api/v1/auth/change-password` (Bearer access) `{current_password, new_password}` → `200` ; 422 si validation, 400 `INVALID_CURRENT_PASSWORD`.
  - `GET /api/v1/auth/me` (Bearer access) → `200 {id, username, email, full_name, is_active, roles, permissions:[...], last_login_at, created_at}`.
  - Helper `current_user() -> User` et `audit(action, module, entity, entity_id, old_values, new_values)` (Task 4, utilisé par tous les services critiques).
- Consomme : `ensure_base_data` (Task 3), `User`, `RefreshToken` (Task 2), `AppError` (Task 1).

- [ ] **Étape 1 : Écrire les tests qui échouent**

`backend/tests/test_auth.py` :
```python
import pytest

from app.extensions import db
from app.models.security import User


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


def test_auth_required(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
```

- [ ] **Étape 2 : Vérifier que les tests échouent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_auth.py -v`
Attendu : échec import (routes/services absents) puis 404/401.

- [ ] **Étape 3 : Implémenter le helper d'audit**

`backend/app/utils/audit.py` :
```python
from flask import request
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.audit import AuditLog


def audit(action, module, entity, entity_id=None, old_values=None, new_values=None):
    user_id = None
    try:
        identity = get_jwt_identity()
        if identity:
            user_id = int(identity)
    except Exception:
        pass
    log = AuditLog(
        user_id=user_id,
        action=action,
        module=module,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else None,
        old_values=old_values,
        new_values=new_values,
        ip_address=request.remote_addr if request else None,
        user_agent=request.user_agent.string[:512] if request and request.user_agent else None,
    )
    db.session.add(log)
    return log
```

`backend/app/utils/__init__.py` :
```python
from app.utils.audit import audit

__all__ = ["audit"]
```

- [ ] **Étape 4 : Implémenter les schémas**

`backend/app/schemas/__init__.py` :
```python
# Schémas marshmallow
```
(peut être vide, présent pour l'import des paquets.)

`backend/app/schemas/auth.py` :
```python
from marshmallow import Schema, fields, validate, validates, ValidationError


class LoginSchema(Schema):
    identifier = fields.String(required=True, validate=validate.Length(min=1, max=255))
    password = fields.String(required=True, validate=validate.Length(min=1, max=128))


class ChangePasswordSchema(Schema):
    current_password = fields.String(required=True)
    new_password = fields.String(
        required=True,
        validate=[
            validate.Length(min=8, max=128),
            validate.Regexp(r"(?=.*[a-z])(?=.*[A-Z])(?=.*\d).*", error="Le mot de passe doit contenir minuscule, majuscule et chiffre."),
        ],
    )


class UserCreateSchema(Schema):
    username = fields.String(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    full_name = fields.String(required=False, allow_none=True, default="")
    role_codes = fields.List(fields.String(), required=False, default=[])


class UserUpdateSchema(Schema):
    email = fields.Email(required=False)
    full_name = fields.String(required=False, allow_none=True)
    role_codes = fields.List(fields.String(), required=False)
```

- [ ] **Étape 5 : Implémenter le service d'authentification**

`backend/app/services/auth_service.py` :
```python
from datetime import datetime, timedelta, timezone

from flask_jwt_extended import create_access_token, create_refresh_token

from app.errors.exceptions import BadRequestError, UnauthorizedError
from app.extensions import db
from app.models.security import RefreshToken, User


class AuthService:
    @staticmethod
    def authenticate(identifier, password):
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()
        if not user or not user.check_password(password):
            raise UnauthorizedError("Identifiants invalides.", code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise UnauthorizedError("Compte désactivé. Contactez l'administrateur.", code="ACCOUNT_DISABLED")
        user.last_login_at = datetime.now(timezone.utc)
        db.session.commit()
        return user

    @staticmethod
    def issue_tokens(user):
        # Le jti du refresh token est généré par nos soins et enregistré en base
        # pour permettre la révocation et la rotation.
        refresh_jti = RefreshToken.generate_jti()
        access = create_access_token(
            identity=str(user.id),
            additional_claims={"username": user.username, "role_codes": user.role_codes},
        )
        refresh = create_refresh_token(
            identity=str(user.id), additional_claims={"jti": refresh_jti}
        )
        token = RefreshToken(
            jti=refresh_jti,
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )
        db.session.add(token)
        db.session.commit()
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": 900,
            "user": user.to_dict(),
        }

    @staticmethod
    def refresh_access_token(refresh_jti):
        token = RefreshToken.query.filter_by(jti=refresh_jti).first()
        if not token or token.revoked or token.expires_at < datetime.now(timezone.utc):
            raise UnauthorizedError("Session expirée ou invalide.", code="INVALID_REFRESH_TOKEN")
        user = db.session.get(User, token.user_id)
        if not user or not user.is_active:
            raise UnauthorizedError("Compte indisponible.", code="ACCOUNT_DISABLED")
        access = create_access_token(
            identity=str(user.id),
            additional_claims={"username": user.username, "role_codes": user.role_codes},
        )
        return {"access_token": access, "token_type": "bearer", "expires_in": 900}

    @staticmethod
    def revoke_refresh_token(refresh_jti):
        token = RefreshToken.query.filter_by(jti=refresh_jti).first()
        if token:
            token.revoked = True
            db.session.commit()

    @staticmethod
    def change_password(user, current_password, new_password):
        if not user.check_password(current_password):
            raise BadRequestError("Mot de passe actuel incorrect.", code="INVALID_CURRENT_PASSWORD")
        user.set_password(new_password)
        db.session.commit()
```

- [ ] **Étape 6 : Implémenter les routes auth**

`backend/app/routes/auth.py` :
```python
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app.errors.exceptions import NotFoundError
from app.extensions import db, limiter
from app.models.security import User
from app.schemas.auth import ChangePasswordSchema, LoginSchema
from app.services.auth_service import AuthService
from app.utils.audit import audit

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.post("/login")
@limiter.limit("5 per minute")
def login():
    data = LoginSchema().load(request.get_json(silent=True) or {})
    user = AuthService.authenticate(data["identifier"], data["password"])
    tokens = AuthService.issue_tokens(user)
    audit("login", "auth", "User", user.id, new_values={"username": user.username})
    return jsonify(tokens), 200


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    jti = get_jwt()["jti"]
    result = AuthService.refresh_access_token(jti)
    return jsonify(result), 200


@bp.post("/logout")
@jwt_required(refresh=True)
def logout():
    jti = get_jwt()["jti"]
    AuthService.revoke_refresh_token(jti)
    audit("logout", "auth", "User")
    return jsonify({"message": "Déconnecté."}), 200


@bp.get("/me")
@jwt_required()
def me():
    user = _get_current_user()
    permissions = sorted({p.code for r in user.roles for p in r.permissions})
    body = user.to_dict()
    body["permissions"] = permissions
    return jsonify(body), 200


@bp.post("/change-password")
@jwt_required()
def change_password():
    data = ChangePasswordSchema().load(request.get_json(silent=True) or {})
    user = _get_current_user()
    AuthService.change_password(user, data["current_password"], data["new_password"])
    audit("change_password", "auth", "User", user.id)
    return jsonify({"message": "Mot de passe modifié."}), 200


def _get_current_user():
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError("Utilisateur introuvable.", code="USER_NOT_FOUND")
    return user
```

`backend/app/routes/__init__.py` (version finale) :
```python
from flask import Blueprint

from app.routes.auth import bp as auth_bp
from app.routes.health import bp as health_bp
from app.routes.roles import bp as roles_bp
from app.routes.users import bp as users_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    for blueprint in (health_bp, auth_bp, users_bp, roles_bp):
        api_v1.register_blueprint(blueprint)
    app.register_blueprint(api_v1)
```
*(users_bp et roles_bp existent après la Task 5 ; enregistrer progressivement pour ne pas casser l'import.)*

- [ ] **Étape 7 : Compléter conftest (fixtures db, seed, auth_headers)**

`backend/tests/conftest.py` (version complète) :
```python
import os

import pytest

from app import create_app
from app.extensions import db
from app.services.seed_service import ensure_base_data


@pytest.fixture(scope="session")
def app():
    application = create_app("testing")
    with application.app_context():
        db.drop_all()
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope="session", autouse=True)
def seed(app):
    with app.app_context():
        ensure_base_data()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_headers(client):
    def _headers(username="admin"):
        from app.models.security import User

        with client.application.app_context():
            demo = {
                "admin": "Admin@123456",
                "operateur": "Operateur@123456",
                "magasinier": "Magasinier@123456",
                "commercial": "Commercial@123456",
                "comptable": "Comptable@123456",
            }
        login = client.post(
            "/api/v1/auth/login",
            json={"identifier": username, "password": demo[username]},
        )
        assert login.status_code == 200
        token = login.get_json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    return _headers
```

> Supprimer le conftest minimal de la Task 1 (remplacé).

- [ ] **Étape 8 : Vérifier que les tests passent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_auth.py -v`
Attendu : tous les tests PASS.

- [ ] **Étape 9 : Commit**

```bash
git add backend/app/routes/auth.py backend/app/routes/__init__.py backend/app/schemas backend/app/services/auth_service.py backend/app/utils backend/tests/conftest.py backend/tests/test_auth.py
git commit -m "feat(backend): authentification JWT complète (login, refresh, logout, change-password, me)"
```

---

## Task 5 : RBAC — décorateurs, routes utilisateurs/rôles/permissions

**Fichiers :**
- Créer : `backend/app/permissions/rbac.py`
- Créer : `backend/app/services/user_service.py`
- Créer : `backend/app/routes/users.py`
- Créer : `backend/app/routes/roles.py`
- Modifier : `backend/app/routes/__init__.py` (final)
- Tester : `backend/tests/test_rbac.py`

**Interfaces :**
- Produit :
  - Décorateur `require_permission(code)` → si utilisateur inconnu/inactif : 401 ; si permission absente : 403 `PERMISSION_DENIED`.
  - `GET /api/v1/users` (user.read, paginé `page`/`limit`) → `{items:[...], page, limit, total}`.
  - `POST /api/v1/users` (user.create) `{username, email, password, full_name, role_codes}` → 201.
  - `GET /api/v1/users/{id}` (user.read) → 200 ; 404 si absent.
  - `PUT /api/v1/users/{id}` (user.update) → 200.
  - `POST /api/v1/users/{id}/roles` (user.update) `{role_codes:[...]}` → 200.
  - `POST /api/v1/users/{id}/deactivate` et `.../activate` (user.deactivate) → 200.
  - `GET /api/v1/roles` (role.read) → liste avec permissions.
  - `GET /api/v1/permissions` (role.read) → liste de codes avec description.
- Consomme : `ensure_base_data`, `User`, `Role`, `Permission`, schémas (Task 4), `audit`.

- [ ] **Étape 1 : Écrire les tests qui échouent**

`backend/tests/test_rbac.py` :
```python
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
    perms = client.get("/api/v1/permissions", headers=headers)
    assert perms.status_code == 200
    assert "product.read" in [p["code"] for p in perms.get_json()]
```

- [ ] **Étape 2 : Vérifier que les tests échouent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_rbac.py -v`
Attendu : 404 (routes absentes).

- [ ] **Étape 3 : Implémenter le décorateur RBAC**

`backend/app/permissions/rbac.py` :
```python
from functools import wraps

from flask_jwt_extended import get_jwt_identity, jwt_required

from app.errors.exceptions import ForbiddenError, UnauthorizedError
from app.extensions import db
from app.models.security import User


def get_current_user():
    identity = get_jwt_identity()
    if not identity:
        raise UnauthorizedError("Authentification requise.", code="UNAUTHENTICATED")
    user = db.session.get(User, int(identity))
    if not user or not user.is_active:
        raise UnauthorizedError("Compte inactif ou introuvable.", code="ACCOUNT_DISABLED")
    return user


def require_permission(permission_code):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user.has_permission(permission_code):
                raise ForbiddenError(
                    f"Permission requise : {permission_code}", code="PERMISSION_DENIED"
                )
            return fn(*args, **kwargs)
        return wrapper
    return decorator
```

- [ ] **Étape 4 : Implémenter le service utilisateur**

`backend/app/services/user_service.py` :
```python
from sqlalchemy import func

from app.errors.exceptions import ConflictError, NotFoundError
from app.extensions import db
from app.models.security import Role, User
from app.schemas.auth import UserCreateSchema, UserUpdateSchema
from app.utils.audit import audit


class UserService:
    @staticmethod
    def list_users(page=1, limit=20, search=None):
        query = User.query
        if search:
            like = f"%{search}%"
            query = query.filter(
                (User.username.ilike(like)) | (User.full_name.ilike(like)) | (User.email.ilike(like))
            )
        total = query.count()
        items = (
            query.order_by(User.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return {"items": [u.to_dict() for u in items], "page": page, "limit": limit, "total": total}

    @staticmethod
    def create_user(data):
        schema = UserCreateSchema()
        validated = schema.load(data)
        if User.query.filter(
            (User.username == validated["username"]) | (User.email == validated["email"])
        ).first():
            raise ConflictError("Nom d'utilisateur ou email déjà utilisé.", code="DUPLICATE_USER")
        user = User(
            username=validated["username"],
            email=validated["email"],
            password=validated["password"],
            full_name=validated.get("full_name") or "",
        )
        user.roles = UserService._resolve_roles(validated.get("role_codes", []))
        db.session.add(user)
        db.session.commit()
        audit("create", "admin", "User", user.id, new_values={"username": user.username})
        return user

    @staticmethod
    def update_user(user_id, data):
        user = UserService._get_or_404(user_id)
        schema = UserUpdateSchema()
        validated = schema.load(data)
        if "email" in validated:
            existing = User.query.filter(User.email == validated["email"], User.id != user.id).first()
            if existing:
                raise ConflictError("Email déjà utilisé.", code="DUPLICATE_EMAIL")
            user.email = validated["email"]
        if "full_name" in validated:
            user.full_name = validated["full_name"] or ""
        if "role_codes" in validated:
            user.roles = UserService._resolve_roles(validated["role_codes"])
        db.session.commit()
        audit("update", "admin", "User", user.id, new_values={"username": user.username})
        return user

    @staticmethod
    def set_active(user_id, is_active):
        user = UserService._get_or_404(user_id)
        user.is_active = is_active
        db.session.commit()
        audit("deactivate" if not is_active else "activate", "admin", "User", user.id,
             new_values={"is_active": is_active})
        return user

    @staticmethod
    def _get_or_404(user_id):
        user = db.session.get(User, user_id)
        if not user:
            raise NotFoundError("Utilisateur introuvable.", code="USER_NOT_FOUND")
        return user

    @staticmethod
    def _resolve_roles(role_codes):
        roles = []
        for code in role_codes:
            role = Role.query.filter_by(code=code).first()
            if role:
                roles.append(role)
        return roles
```

- [ ] **Étape 5 : Implémenter les routes utilisateurs et rôles**

`backend/app/routes/users.py` :
```python
from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.permissions.rbac import get_current_user, require_permission
from app.services.user_service import UserService
from app.utils.audit import audit

bp = Blueprint("users", __name__, url_prefix="/users")


@bp.get("")
@require_permission("user.read")
def list_users():
    page = max(int(request.args.get("page", 1)), 1)
    limit = min(max(int(request.args.get("limit", 20)), 1), 100)
    search = request.args.get("search")
    return jsonify(UserService.list_users(page, limit, search)), 200


@bp.post("")
@require_permission("user.create")
def create_user():
    data = request.get_json(silent=True) or {}
    user = UserService.create_user(data)
    return jsonify(user.to_dict()), 201


@bp.get("/<int:user_id>")
@require_permission("user.read")
def get_user(user_id):
    user = UserService._get_or_404(user_id)
    return jsonify(user.to_dict()), 200


@bp.put("/<int:user_id>")
@require_permission("user.update")
def update_user(user_id):
    user = UserService.update_user(user_id, request.get_json(silent=True) or {})
    return jsonify(user.to_dict()), 200


@bp.post("/<int:user_id>/roles")
@require_permission("user.update")
def assign_roles(user_id):
    data = request.get_json(silent=True) or {}
    if "role_codes" not in data:
        raise ValidationError("Le champ role_codes est requis.", code="MISSING_ROLE_CODES")
    user = UserService.update_user(user_id, {"role_codes": data["role_codes"]})
    return jsonify(user.to_dict()), 200


@bp.post("/<int:user_id>/deactivate")
@require_permission("user.deactivate")
def deactivate(user_id):
    user = UserService.set_active(user_id, False)
    return jsonify(user.to_dict()), 200


@bp.post("/<int:user_id>/activate")
@require_permission("user.deactivate")
def activate(user_id):
    user = UserService.set_active(user_id, True)
    return jsonify(user.to_dict()), 200
```

`backend/app/routes/roles.py` :
```python
from flask import Blueprint, jsonify

from app.models.security import Permission, Role
from app.permissions.rbac import require_permission

bp = Blueprint("roles", __name__, url_prefix="/roles")


@bp.get("")
@require_permission("role.read")
def list_roles():
    roles = Role.query.order_by(Role.id).all()
    return jsonify([r.to_dict() for r in roles]), 200


@bp.get("/permissions")
@require_permission("role.read")
def list_permissions():
    permissions = Permission.query.order_by(Permission.code).all()
    return jsonify([p.to_dict() for p in permissions]), 200
```
*(Route `/permissions` sous `/roles` pour respecter la structure ; documentée dans `docs/API.md`.)*

- [ ] **Étape 6 : Mettre à jour `register_blueprints` (final)**

`backend/app/routes/__init__.py` :
```python
from flask import Blueprint

from app.routes.auth import bp as auth_bp
from app.routes.health import bp as health_bp
from app.routes.roles import bp as roles_bp
from app.routes.users import bp as users_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    for blueprint in (health_bp, auth_bp, users_bp, roles_bp):
        api_v1.register_blueprint(blueprint)
    app.register_blueprint(api_v1)
```

- [ ] **Étape 7 : Vérifier que les tests passent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_rbac.py -v`
Attendu : tous les tests PASS.

- [ ] **Étape 8 : Commit**

```bash
git add backend/app/permissions/rbac.py backend/app/services/user_service.py backend/app/routes/users.py backend/app/routes/roles.py backend/app/routes/__init__.py backend/tests/test_rbac.py
git commit -m "feat(backend): RBAC granulaire, administration utilisateurs/rôles/permissions"
```

---

## Task 6 : Enrichissement des tests de sécurité et validation

**Fichiers :**
- Créer : `backend/tests/test_security.py`
- Modifier : `backend/tests/conftest.py` si nécessaire

**Objectif :** valider la couche sécurité OWASP du socle (masse d'assignation, validation, rate limiting hors test, erreurs structurées, 404 JSON).

- [ ] **Étape 1 : Écrire les tests qui échouent (ou sont verts, à vérifier)**

`backend/tests/test_security.py` :
```python
def test_mass_assignment_rejected(client, auth_headers):
    # tenter d'injecter is_active / roles via le payload de création
    resp = client.post(
        "/api/v1/users",
        json={
            "username": "hacker",
            "email": "hacker@gestboulan.local",
            "password": "MotDePasse!1",
            "is_active": True,
            "roles": ["ADMINISTRATEUR"],
        },
        headers=auth_headers("admin"),
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["is_active"] is True  # valeur par défaut
    assert body["roles"] == []  # ni is_active ni roles ne sont modifiables via ce payload


def test_invalid_json_returns_422(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "", "password": "x"},
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_error_format_is_uniform(client):
    resp = client.get("/api/v1/users/99999", headers=auth_headers("admin"))
    assert resp.status_code == 404
    body = resp.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "USER_NOT_FOUND"
    assert "message" in body["error"]


def test_unknown_route_returns_json_404(client):
    resp = client.get("/api/v1/route-inconnue")
    assert resp.status_code == 404
    assert resp.get_json()["success"] is False
```

> `test_invalid_json_returns_422` exige que `ValidationError` (marshmallow) soit convertie en 422 JSON. Le handler HTTP par défaut de Flask renvoie 400 ; le handler marshmallow est ajouté à l'étape 3.

- [ ] **Étape 2 : Vérifier l'état actuel**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_security.py -v`
Attendu : `test_invalid_json_returns_422` échoue (400 au lieu de 422) ; les autres passent ou échouent selon les cas.

- [ ] **Étape 3 : Ajouter le handler d'erreur marshmallow**

Modifier `backend/app/errors/handlers.py` — ajouter :
```python
from marshmallow import ValidationError as MarshmallowValidationError


def register_error_handlers(app):
    @app.errorhandler(MarshmallowValidationError)
    def handle_marshmallow_validation(e):
        return (
            jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Données invalides.",
                        "details": e.messages,
                    },
                }
            ),
            422,
        )
    # ... autres handlers inchangés ...
```

- [ ] **Étape 4 : Vérifier que tous les tests passent**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest tests/test_security.py -v`
Attendu : 4 tests PASS.

- [ ] **Étape 5 : Commit**

```bash
git add backend/app/errors/handlers.py backend/tests/test_security.py
git commit -m "feat(backend): validation 422 JSON + tests sécurité (mass assignment, erreurs uniformes)"
```

---

## Task 7 : Docker de base (postgres, redis, backend)

**Fichiers :**
- Créer : `backend/Dockerfile`
- Créer : `docker-compose.yml`
- Créer : `.env.example` (racine)

**Interfaces :**
- Produit : `docker compose up -d postgres redis` → PostgreSQL sur `localhost:5432` (user `gestboulan`/`gestboulan`, db `gestboulan` + `gestboulan_test`), Redis sur `localhost:6379`. `docker compose up --build backend` → API sur `http://localhost:5000`.

- [ ] **Étape 1 : Écrire le Dockerfile backend**

`backend/Dockerfile` :
```dockerfile
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["flask", "--app", "run", "run", "--host=0.0.0.0", "--port=5000"]
```

- [ ] **Étape 2 : Écrire docker-compose.yml**

`docker-compose.yml` :
```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: gestboulan
      POSTGRES_PASSWORD: gestboulan
      POSTGRES_DB: gestboulan
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U gestboulan"]
      interval: 5s
      timeout: 5s
      retries: 10
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 10
    restart: unless-stopped

  backend:
    build: ./backend
    environment:
      APP_ENV: development
      SECRET_KEY: ${SECRET_KEY:-dev-secret}
      JWT_SECRET_KEY: ${JWT_SECRET_KEY:-dev-jwt-secret}
      DATABASE_URL: postgresql://gestboulan:gestboulan@postgres:5432/gestboulan
      REDIS_URL: redis://redis:6379/0
      CORS_ORIGINS: http://localhost:3000
    ports:
      - "5000:5000"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    restart: unless-stopped

volumes:
  pgdata:
```

- [ ] **Étape 3 : Écrire .env.example racine**

`.env.example` :
```
# Copier vers .env et adapter
SECRET_KEY=change-me
JWT_SECRET_KEY=change-me
CORS_ORIGINS=http://localhost:3000
POSTGRES_USER=gestboulan
POSTGRES_PASSWORD=gestboulan
```

- [ ] **Étape 4 : Démarrer et vérifier**

Lancer :
```bash
docker compose up -d postgres redis
docker compose exec postgres psql -U gestboulan -c "CREATE DATABASE gestboulan_test;"
docker compose up --build backend
```
Attendu : PostgreSQL et Redis opérationnels ; `/health` et `/ready` répondent 200 sur `http://localhost:5000`.

- [ ] **Étape 5 : Relancer toute la suite de tests**

Lancer : `cd backend && source .venv/bin/activate && python -m pytest -v`
Attendu : tous les tests passent (health, models, seed, auth, rbac, security).

- [ ] **Étape 6 : Commit**

```bash
git add backend/Dockerfile docker-compose.yml .env.example
git commit -m "feat(docker): socle Docker Compose (postgres, redis, backend)"
```

---

## Task 8 : Documentation (README, ARCHITECTURE, notes API)

**Fichiers :**
- Créer : `README.md`
- Créer : `docs/ARCHITECTURE.md`

- [ ] **Étape 1 : Écrire README.md**

`README.md` :
```markdown
# GestBoulan — ERP de gestion d'une usine de boulangerie & agroalimentaire

Application de gestion intégrée (ERP/MRP) pour une usine de production de pains,
gâteaux, biscuits, viennoiseries et friandises : approvisionnement, matières premières,
recettes, stock, production, lots, qualité, clients, commandes, livraisons,
facturation, paiements, comptabilité, reporting.

## Stack

- Backend : Python 3.13, Flask, SQLAlchemy, PostgreSQL, JWT, Celery, Redis
- Frontend : Next.js, TypeScript, Tailwind CSS, shadcn/ui, RTK Query
- Infra : Docker Compose

## Démarrage rapide (développement)

```bash
# 1. Copier l'environnement
cp .env.example .env

# 2. Démarrer l'infrastructure (base de données + cache)
docker compose up -d postgres redis
docker compose exec postgres psql -U gestboulan -c "CREATE DATABASE gestboulan_test;"

# 3. Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export FLASK_APP=run.py
flask db upgrade
flask seed-demo   # (jalon suivants) ou import du seed de base dans la console
python run.py
# API sur http://localhost:5000  — /health, /api/v1/auth/login

# 4. Tests
python -m pytest
```

## Comptes de démonstration (NE JAMAIS utiliser en production)

| Utilisateur | Mot de passe | Rôle |
|---|---|---|
| admin | Admin@123456 | Administrateur |
| directeur | Directeur@123456 | Directeur |
| resp_prod | Production@123456 | Responsable production |
| magasinier | Magasinier@123456 | Magasinier |
| qualite | Qualite@123456 | Responsable qualité |
| commercial | Commercial@123456 | Commercial |
| comptable | Comptable@123456 | Comptable |
| operateur | Operateur@123456 | Opérateur |

## Documentation

Voir `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API.md`, `docs/SECURITY.md`,
`docs/ACCOUNTING.md`, `docs/PRODUCTION.md`, `docs/STOCK.md`, `docs/DEPLOYMENT.md`, `docs/TESTING.md`.
```

- [ ] **Étape 2 : Écrire docs/ARCHITECTURE.md**

`docs/ARCHITECTURE.md` :
```markdown
# Architecture

## Vue d'ensemble

Monorepo `GestBoulan/` :
- `backend/` : API REST Flask (architecture en couches)
- `frontend/` : application Next.js (jalon frontend)
- `docs/` : documentation
- `docker-compose.yml` : postgres, redis, backend (frontend, celery, nginx à venir)

## Couches backend

routes (blueprints) → services (règles métier, transactions) → repositories → models
Validation : marshmallow (schemas) côté entrée ; sérialisation côté sortie.
Erreurs : `AppError` centralisées → JSON homogène `{success, error:{code, message, details}}`.

## Dépendances principales (et justification)

| Dépendance | Justification |
|---|---|
| Flask 3 | Framework HTTP demandé au cahier des charges |
| Flask-SQLAlchemy 3 | ORM, intégration SQLAlchemy 2 |
| Flask-Migrate/Alembic | Migrations de schéma |
| Flask-JWT-Extended | Access/refresh tokens JWT, RBAC |
| Flask-Limiter | Rate limiting (protection brute force) |
| Flask-Cors | CORS restrictif |
| marshmallow | Validation & sérialisation |
| psycopg2-binary | Driver PostgreSQL |
| Celery + Redis | Tâches asynchrones (notifications, jobs lourds) |
| flasgger | Documentation OpenAPI/Swagger |
| pytest | Tests unitaires/intégration |

## Sécurité

- Mots de passe hashés (werkzeug, PBKDF2)
- JWT access 15 min / refresh 7 j, rotation, révocation en base
- RBAC côté backend (jamais seulement côté frontend)
- Rate limiting sur login et API
- Secrets via variables d'environnement, `.env.example` versionné
- Transactions SQL pour opérations critiques
```

- [ ] **Étape 3 : Commit**

```bash
git add README.md docs/ARCHITECTURE.md
git commit -m "docs: README et architecture du socle"
```

---

## Auto-revue du plan

**Couverture spec** (jalon 1 uniquement) : socle Flask (Task 1) ✓ ; modèles sécurité/audit/notification (Task 2) ✓ ; permissions+rôles+seed (Task 3) ✓ ; auth complète (Task 4) ✓ ; RBAC + admin users (Task 5) ✓ ; sécurité/validation (Task 6) ✓ ; Docker base (Task 7) ✓ ; docs (Task 8) ✓. Les modules référentiels/stock/achats/recettes/production/ventes/compta/frontend sont couverts par les jalons suivants.

**Placeholders :** aucun « TBD » restant ; le code des routes user/roles est complet ; le handler marshmallow est intégré dans le fichier final.

**Cohérence des types :** `ensure_base_data()` (Task 3) utilisé par conftest (Task 4) et tests seed ; `require_permission` (Task 5) signé `(permission_code: str)` partout ; `User.to_dict()` inclut `roles` ; `auth_headers(username)` mappe les mots de passe démo définis en Task 3.
