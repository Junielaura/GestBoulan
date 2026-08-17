import json
import os

from flask import Blueprint, jsonify

bp = Blueprint("config_public", __name__, url_prefix="/config")

DEFAULT_THEME = {
    "company": {
        "name": "GestBoulan",
        "slogan": "Pilotez votre usine avec précision, du blé à la vente.",
        "tagline": "Production, matières premières, traçabilité, ventes et comptabilité. Un ERP fiable pour une boulangerie industrielle.",
    },
    "colors": {
        "primary": "#0E8C8C",
        "primary_hover": "#0D7A7A",
        "primary_deep": "#0A5C5C",
        "accent": "#D97706",
        "accent_soft": "#F5E6C8",
        "background": "#F4F5F6",
    },
}


def _load_theme():
    raw = os.getenv("APP_THEME")
    if not raw:
        return DEFAULT_THEME
    try:
        merged = json.loads(raw)
        for key in ("company", "colors"):
            if key in DEFAULT_THEME:
                merged.setdefault(key, {})
                merged[key] = {**DEFAULT_THEME[key], **merged.get(key, {})}
        return merged
    except json.JSONDecodeError:
        return DEFAULT_THEME


@bp.get("/public")
def public_config():
    return jsonify(_load_theme()), 200
