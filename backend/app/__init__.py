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

    from app import models  # noqa: F401  enregistre les modèles sur db.metadata

    return app
