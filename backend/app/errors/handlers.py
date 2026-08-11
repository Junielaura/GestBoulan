from flask import jsonify
from marshmallow import ValidationError as MarshmallowValidationError
from werkzeug.exceptions import HTTPException

from app.errors.exceptions import AppError

FRENCH_HTTP_MESSAGES = {
    400: "Requête invalide.",
    401: "Non authentifié.",
    403: "Accès refusé.",
    404: "Ressource introuvable.",
    405: "Méthode non autorisée.",
    409: "Conflit.",
    422: "Données invalides.",
    429: "Trop de requêtes. Réessayez plus tard.",
    500: "Erreur interne du serveur.",
}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        return (
            jsonify(
                {"success": False, "error": {"code": e.code, "message": e.message, "details": e.details}}
            ),
            e.status_code,
        )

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

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return (
            jsonify(
                {
                    "success": False,
                    "error": {
                        "code": e.name.upper().replace(" ", "_"),
                        "message": FRENCH_HTTP_MESSAGES.get(e.code, "Une erreur est survenue."),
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
