from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db import get_db
from app.models import User, Ticket, Message, UserRole, SenderType
from app.schemas import MessageCreate, MessageOut
from app.deps import get_current_user

router = APIRouter(prefix="/tickets", tags=["messages"])


@router.get("/{ticket_id}/messages", response_model=list[MessageOut])
async def list_messages(ticket_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})
    if user.role == UserRole.customer and ticket.customer_id != user.id:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})
    result = await db.execute(select(Message).where(Message.ticket_id == ticket_id).order_by(Message.created_at))
    return result.scalars().all()


@router.post("/{ticket_id}/messages", response_model=MessageOut, status_code=201)
async def add_message(ticket_id: int, body: MessageCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})
    if user.role == UserRole.customer and ticket.customer_id != user.id:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})
    sender = SenderType.customer if user.role == UserRole.customer else SenderType.staff
    msg = Message(ticket_id=ticket_id, sender_type=sender, content=body.content)
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg
