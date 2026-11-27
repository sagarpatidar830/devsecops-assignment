from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db import get_db
from app.models import User, Escalation
from app.schemas import EscalationOut, EscalationDecisionUpdate
from app.deps import require_staff
from app.services.refund_service import handle_escalation_decision

router = APIRouter(prefix="/escalations", tags=["escalations"])


@router.get("", response_model=list[EscalationOut])
async def list_escalations(user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Escalation).order_by(Escalation.created_at.desc()))
    return result.scalars().all()


@router.get("/{esc_id}", response_model=EscalationOut)
async def get_escalation(esc_id: int, user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Escalation).where(Escalation.id == esc_id))
    esc = result.scalar_one_or_none()
    if not esc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Escalation not found"})
    return esc


@router.post("/{esc_id}/decision", response_model=EscalationOut)
async def decide_escalation(
    esc_id: int,
    body: EscalationDecisionUpdate,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await handle_escalation_decision(db, esc_id, body.decision, body.internal_note, user)
