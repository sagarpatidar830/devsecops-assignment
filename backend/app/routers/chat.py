from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db import get_db
from app.models import User, Ticket, UserRole
from app.schemas import ChatRequest, ChatResponse, MessageOut
from app.deps import get_current_user
from app.services.agent import run_agent

router = APIRouter(prefix="/tickets", tags=["chat"])


@router.post("/{ticket_id}/chat", response_model=ChatResponse)
async def chat(
    ticket_id: int,
    body: ChatRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.role != UserRole.customer:
        raise HTTPException(403, detail={"code": "FORBIDDEN", "message": "Chat is for customers only"})

    res = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = res.scalar_one_or_none()
    if not ticket or ticket.customer_id != user.id:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})

    new_messages = await run_agent(db, ticket_id, user, body.content)
    return {"messages": [MessageOut.model_validate(m) for m in new_messages]}
