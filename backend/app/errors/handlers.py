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
