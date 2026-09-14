from flask import request
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.audit import AuditLog


def audit(action, module, entity, entity_id=None, old_values=None, new_values=None, user_id=None, result=None):
    if user_id is None:
        try:
            identity = get_jwt_identity()
            if identity:
                user_id = int(identity)
        except RuntimeError:
            pass
    log = AuditLog(
        user_id=user_id,
        action=action,
        module=module,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else None,
        result=result,
        old_values=old_values,
        new_values=new_values,
        ip_address=request.remote_addr if request else None,
        user_agent=request.user_agent.string[:512] if request and request.user_agent else None,
    )
    db.session.add(log)
    db.session.flush()
    return log
