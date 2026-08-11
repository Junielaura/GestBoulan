from flask import Blueprint

from app.routes.auth import bp as auth_bp
from app.routes.health import bp as health_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    for blueprint in (health_bp, auth_bp):
        api_v1.register_blueprint(blueprint)
    app.register_blueprint(api_v1)
