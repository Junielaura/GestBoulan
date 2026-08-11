from flask import Blueprint

from app.routes.auth import bp as auth_bp
from app.routes.health import bp as health_bp
from app.routes.roles import bp as roles_bp
from app.routes.users import bp as users_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    app.register_blueprint(health_bp)                 # /health, /ready at root
    for blueprint in (auth_bp, users_bp, roles_bp):   # /api/v1/... under api_v1
        api_v1.register_blueprint(blueprint)
    app.register_blueprint(api_v1)
