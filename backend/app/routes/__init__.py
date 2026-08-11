from flask import Blueprint

from app.routes.auth import bp as auth_bp
from app.routes.health import bp as health_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    app.register_blueprint(health_bp)                 # /health, /ready at root
    api_v1.register_blueprint(auth_bp)
    app.register_blueprint(api_v1)
