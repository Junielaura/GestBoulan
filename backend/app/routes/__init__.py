from flask import Blueprint

from app.routes.auth import bp as auth_bp
from app.routes.health import bp as health_bp
from app.routes.purchasing import make_blueprints as make_purchasing_blueprints
from app.routes.reference import make_blueprints
from app.routes.recipes import build_recipes_blueprint
from app.routes.roles import bp as roles_bp
from app.routes.production import build_production_blueprint
from app.routes.stock import build_stock_blueprint
from app.routes.traceability import build_traceability_blueprint
from app.routes.users import bp as users_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    app.register_blueprint(health_bp)
    for blueprint in (auth_bp, users_bp, roles_bp):
        api_v1.register_blueprint(blueprint)
    for bp in make_blueprints().values():
        api_v1.register_blueprint(bp)
    for bp in make_purchasing_blueprints():
        api_v1.register_blueprint(bp)
    api_v1.register_blueprint(build_stock_blueprint())
    api_v1.register_blueprint(build_recipes_blueprint())
    api_v1.register_blueprint(build_production_blueprint())
    api_v1.register_blueprint(build_traceability_blueprint())
    app.register_blueprint(api_v1)
