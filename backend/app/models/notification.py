from datetime import datetime, timezone

from app.extensions import db
from app.models.base import TimestampMixin


class Notification(TimestampMixin, db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False, default="", server_default="")
    type = db.Column(db.String(50), nullable=False, default="INFO", server_default="INFO")  # INFO, WARNING, SUCCESS, DANGER
    read = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    link = db.Column(db.String(255))

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "type": self.type,
            "read": self.read,
            "link": self.link,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
