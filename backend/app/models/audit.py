from datetime import datetime, timezone

from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = db.Column(db.String(100), nullable=False)
    module = db.Column(db.String(100), nullable=False)
    entity = db.Column(db.String(100), nullable=False)
    entity_id = db.Column(db.String(50), nullable=True)
    result = db.Column(db.String(50), nullable=True, info="Résultat de l'opération : CONFORME, NON_CONFORME, PARTIELLEMENT_CONFORME, RÉUSSI, ÉCHEC")
    old_values = db.Column(JSONB)
    new_values = db.Column(JSONB)
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(Text)

    user = db.relationship("User", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.user.username if self.user else None,
            "action": self.action,
            "module": self.module,
            "entity": self.entity,
            "entity_id": self.entity_id,
            "result": self.result,
            "old_values": self.old_values,
            "new_values": self.new_values,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "ip_address": self.ip_address,
        }
