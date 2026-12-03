from typing import Any, Dict, Optional
from .models import AuditLog


def log_audit_event(
    *,
    user: Optional[Any],
    action: str,
    entity_type: str,
    entity_id: Any,
    old_values: Optional[Dict[str, Any]] = None,
    new_values: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Centralized audit logging helper called from service layers."""
    return AuditLog.objects.create(
        user=user if getattr(user, 'is_authenticated', False) else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        old_values=old_values or {},
        new_values=new_values or {},
    )

