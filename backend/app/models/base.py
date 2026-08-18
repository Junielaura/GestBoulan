from datetime import datetime, timezone

from app.extensions import db


class SoftDeleteMixin:
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def soft_delete(self):
        self.is_active = False
        self.deactivated_at = datetime.now(timezone.utc)

    def reactivate(self):
        self.is_active = True
        self.deactivated_at = None


class TimestampMixin:
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=db.func.now(),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=db.func.now(),
    )


class VersionMixin:
    """Verrouillage optimiste : la version doit être fournie au PUT et
    comparée en base. Un décalage renvoie un 409 (conflit)."""

    version = db.Column(db.Integer, nullable=False, default=1, server_default="1")

    def bump_version(self):
        self.version = (self.version or 1) + 1
