import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token
from werkzeug.security import check_password_hash, generate_password_hash

from app.errors.exceptions import BadRequestError, UnauthorizedError, ValidationError
from app.extensions import db
from app.models.security import RefreshToken, User


def _access_token_lifetime_seconds():
    """Durée de vie du token d'accès issue de la configuration (fallback 15 min)."""
    val = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", timedelta(minutes=15))
    if isinstance(val, timedelta):
        return int(val.total_seconds())
    return int(val)


class AuthService:
    @staticmethod
    def authenticate(identifier, password):
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()
        if not user or not user.check_password(password):
            raise UnauthorizedError("Email ou mot de passe invalides.", code="INVALID_CREDENTIALS")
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
            "expires_in": _access_token_lifetime_seconds(),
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
        return {"access_token": access, "token_type": "bearer", "expires_in": _access_token_lifetime_seconds()}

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

    @staticmethod
    def request_password_reset(email):
        user = User.query.filter_by(email=email).first()
        # Ne pas révéler si l'email existe ou non (anti-énumération).
        if not user or not user.is_active:
            return None
        token = secrets.token_urlsafe(32)
        user.reset_token_hash = generate_password_hash(token)
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.session.commit()
        return token

    @staticmethod
    def reset_password(token, new_password):
        if not token:
            raise ValidationError("Token de réinitialisation requis.", code="MISSING_RESET_TOKEN")
        # Scanne les utilisateurs ayant un reset token non expiré (rare).
        users = User.query.filter(User.reset_token_hash.isnot(None)).all()
        user = None
        for candidate in users:
            if (
                candidate.reset_token_expires_at
                and candidate.reset_token_expires_at > datetime.now(timezone.utc)
                and check_password_hash(candidate.reset_token_hash, token)
            ):
                user = candidate
                break
        if not user:
            raise BadRequestError(
                "Token de réinitialisation invalide ou expiré.", code="INVALID_RESET_TOKEN"
            )
        user.set_password(new_password)
        user.reset_token_hash = None
        user.reset_token_expires_at = None
        db.session.commit()
        return user
