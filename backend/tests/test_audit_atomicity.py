from app.models.audit import AuditLog
from app.extensions import db


def test_audit_does_not_commit_transaction(app):
    with app.app_context():
        from app.utils.audit import audit
        log = audit("test", "unit", "AuditLog", entity_id=1)
        # flush() a affecté un id, mais le log n'est pas commité : il est
        # toujours dans la session (identité) et un rollback l'annule.
        assert log.id is not None
        assert log in db.session
        db.session.rollback()
        assert AuditLog.query.count() == 0