from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.security import Role, User
from app.schemas.auth import UserCreateSchema, UserUpdateSchema
from app.utils.audit import audit


class UserService:
    @staticmethod
    def list_users(page=1, limit=20, search=None):
        query = User.query
        if search:
            like = f"%{search}%"
            query = query.filter(
                (User.username.ilike(like)) | (User.full_name.ilike(like)) | (User.email.ilike(like))
            )
        total = query.count()
        items = (
            query.order_by(User.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return {"items": [u.to_dict() for u in items], "page": page, "limit": limit, "total": total}

    @staticmethod
    def create_user(data):
        schema = UserCreateSchema()
        validated = schema.load(data)
        if User.query.filter(User.username == validated["username"]).first():
            raise ConflictError("Nom d'utilisateur déjà utilisé.", code="DUPLICATE_USER")
        if User.query.filter(User.email == validated["email"]).first():
            raise ConflictError("Email déjà utilisé.", code="DUPLICATE_EMAIL")
        user = User(
            username=validated["username"],
            email=validated["email"],
            password=validated["password"],
            full_name=validated.get("full_name") or "",
        )
        user.roles = UserService._resolve_roles(validated.get("role_codes", []))
        db.session.add(user)
        db.session.commit()
        audit("create", "users", "User", user.id, new_values={"username": user.username})
        return user

    @staticmethod
    def update_user(user_id, data):
        user = UserService._get_or_404(user_id)
        schema = UserUpdateSchema()
        validated = schema.load(data)
        if "email" in validated:
            existing = User.query.filter(User.email == validated["email"], User.id != user.id).first()
            if existing:
                raise ConflictError("Email déjà utilisé.", code="DUPLICATE_EMAIL")
            user.email = validated["email"]
        if "full_name" in validated:
            user.full_name = validated["full_name"] or ""
        if "role_codes" in validated:
            user.roles = UserService._resolve_roles(validated["role_codes"])
        db.session.commit()
        audit("update", "users", "User", user.id, new_values={"username": user.username})
        return user

    @staticmethod
    def set_active(user_id, is_active):
        user = UserService._get_or_404(user_id)
        user.is_active = is_active
        db.session.commit()
        audit("deactivate" if not is_active else "activate", "users", "User", user.id,
             new_values={"is_active": is_active})
        return user

    @staticmethod
    def _get_or_404(user_id):
        user = db.session.get(User, user_id)
        if not user:
            raise NotFoundError("Utilisateur introuvable.", code="USER_NOT_FOUND")
        return user

    @staticmethod
    def _resolve_roles(role_codes):
        roles = []
        for code in role_codes:
            role = Role.query.filter_by(code=code).first()
            if not role:
                raise ValidationError(f"Rôle inconnu : {code}", code="UNKNOWN_ROLE")
            roles.append(role)
        return roles
