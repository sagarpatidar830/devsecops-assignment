from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.db import get_db
from app.models import User, Ticket, UserRole, TicketStatus, TicketPriority
from app.schemas import TicketCreate, TicketOut, TicketStatusUpdate
from app.deps import get_current_user

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketOut, status_code=201)
async def create_ticket(body: TicketCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ticket = Ticket(
        customer_id=user.id,
        order_id=body.order_id,
        subject=body.subject,
        description=body.description,
        category=body.category,
        priority=body.priority,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return ticket


@router.get("", response_model=list[TicketOut])
async def list_tickets(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    status: Optional[TicketStatus] = None,
    priority: Optional[TicketPriority] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
):
    query = select(Ticket)
    if user.role == UserRole.customer:
        query = query.where(Ticket.customer_id == user.id)
    if status:
        query = query.where(Ticket.status == status)
    if priority:
        query = query.where(Ticket.priority == priority)
    if category:
        query = query.where(Ticket.category == category)
    if search:
        query = query.where(or_(Ticket.subject.ilike(f"%{search}%"), Ticket.description.ilike(f"%{search}%")))
    query = query.order_by(Ticket.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{ticket_id}", response_model=TicketOut)
async def get_ticket(ticket_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})
    if user.role == UserRole.customer and ticket.customer_id != user.id:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})
    return ticket


@router.patch("/{ticket_id}/status", response_model=TicketOut)
async def update_ticket_status(ticket_id: int, body: TicketStatusUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if user.role == UserRole.customer:
        raise HTTPException(403, detail={"code": "FORBIDDEN", "message": "Staff access required"})
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Ticket not found"})
    ticket.status = body.status
    await db.commit()
    await db.refresh(ticket)
    return ticket
