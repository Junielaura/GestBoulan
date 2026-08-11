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
    audit("login", "auth", "User", user.id, new_values={"username": user.username}, user_id=user.id)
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
