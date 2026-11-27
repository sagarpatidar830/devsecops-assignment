"""Audit service helper."""
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import AuditEvent


async def record_audit(
    db: AsyncSession,
    actor_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | None,
    metadata: dict | None = None,
) -> None:
    event = AuditEvent(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_=metadata or {},
    )
    db.add(event)
    # caller commits
