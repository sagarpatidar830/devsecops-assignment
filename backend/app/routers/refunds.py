from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db import get_db
from app.models import User, Refund, Order, UserRole
from app.schemas import RefundCreate, RefundOut
from app.deps import get_current_user, require_staff
from app.services.refund_service import request_refund

router = APIRouter(prefix="/refunds", tags=["refunds"])


@router.get("", response_model=list[RefundOut])
async def list_refunds(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    query = select(Refund)
    if user.role == UserRole.customer:
        # only own orders' refunds
        subq = select(Order.id).where(Order.customer_id == user.id)
        query = query.where(Refund.order_id.in_(subq))
    result = await db.execute(query.order_by(Refund.created_at.desc()))
    return result.scalars().all()


@router.post("", response_model=RefundOut, status_code=201)
async def create_refund(body: RefundCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if user.role != UserRole.customer:
        raise HTTPException(403, detail={"code": "FORBIDDEN", "message": "Only customers can request refunds"})
    return await request_refund(
        db=db, user=user,
        order_id=body.order_id,
        amount=body.amount,
        reason=body.reason,
        idempotency_key=body.idempotency_key,
        ticket_id=body.ticket_id,
    )


@router.get("/{refund_id}", response_model=RefundOut)
async def get_refund(refund_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Refund).where(Refund.id == refund_id))
    refund = result.scalar_one_or_none()
    if not refund:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Refund not found"})
    if user.role == UserRole.customer:
        order_res = await db.execute(select(Order).where(Order.id == refund.order_id))
        order = order_res.scalar_one_or_none()
        if not order or order.customer_id != user.id:
            raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Refund not found"})
    return refund
