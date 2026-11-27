"""
Refund business logic. Backend is the final authority – the LLM cannot bypass these checks.
"""
import logging
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException

from app.config import get_settings
from app.models import (
    User, Order, Refund, Escalation, Ticket,
    RefundStatus, TicketStatus, TicketPriority, OrderStatus
)
from app.services.payment import process_payment_refund, PaymentError
from app.services.audit import record_audit

settings = get_settings()
logger = logging.getLogger(__name__)


async def request_refund(
    db: AsyncSession,
    user: User,
    order_id: int,
    amount: float,
    reason: str,
    idempotency_key: str,
    ticket_id: int | None = None,
) -> Refund:
    # 1. Idempotency check first (return existing immediately)
    res = await db.execute(select(Refund).where(Refund.idempotency_key == idempotency_key))
    existing = res.scalar_one_or_none()
    if existing:
        return existing

    # 2. Ownership check
    res = await db.execute(select(Order).where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order or order.customer_id != user.id:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Order not found"})

    # 3. Order must be delivered
    if order.status != OrderStatus.delivered:
        raise HTTPException(400, detail={"code": "NOT_DELIVERED", "message": "Refund is only available for delivered orders"})

    # 4. Within return window
    if order.delivery_date is None:
        raise HTTPException(400, detail={"code": "NOT_DELIVERED", "message": "Order has no delivery date"})

    delivery_dt = order.delivery_date
    if delivery_dt.tzinfo is None:
        delivery_dt = delivery_dt.replace(tzinfo=timezone.utc)
    days_since = (datetime.now(timezone.utc) - delivery_dt).days
    if days_since > settings.RETURN_WINDOW_DAYS:
        raise HTTPException(400, detail={
            "code": "WINDOW_EXPIRED",
            "message": f"Return window of {settings.RETURN_WINDOW_DAYS} days has expired ({days_since} days since delivery)"
        })

    # 5. Amount ≤ order total minus already refunded
    res = await db.execute(
        select(func.coalesce(func.sum(Refund.amount), 0.0))
        .where(Refund.order_id == order_id)
        .where(Refund.status.in_([RefundStatus.processed, RefundStatus.pending_review, RefundStatus.approved]))
    )
    already_refunded = res.scalar()
    available = order.total_amount - already_refunded
    if amount > available:
        raise HTTPException(400, detail={
            "code": "AMOUNT_EXCEEDS_AVAILABLE",
            "message": f"Requested ₹{amount} exceeds available ₹{available:.2f} (order ₹{order.total_amount} − already refunded ₹{already_refunded:.2f})"
        })

    # 6. No existing active refund for this order
    res = await db.execute(
        select(Refund).where(
            Refund.order_id == order_id,
            Refund.status.in_([RefundStatus.pending_review, RefundStatus.processed, RefundStatus.approved])
        )
    )
    if res.scalar_one_or_none():
        raise HTTPException(409, detail={"code": "REFUND_EXISTS", "message": "An active refund already exists for this order"})

    # 7. High-value → escalate, never auto-process
    if amount > settings.REFUND_AUTO_LIMIT:
        refund = Refund(
            order_id=order_id,
            ticket_id=ticket_id,
            amount=amount,
            reason=reason,
            status=RefundStatus.pending_review,
            requested_by=user.id,
            idempotency_key=idempotency_key,
        )
        db.add(refund)
        await db.flush()

        esc = Escalation(
            ticket_id=ticket_id or _get_or_create_system_ticket_id(user.id),
            refund_id=refund.id,
            summary=f"High-value refund request of ₹{amount:.2f} for order #{order_id}",
            priority=TicketPriority.high,
        )
        # If we have a real ticket, also update its status
        if ticket_id:
            t_res = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
            tkt = t_res.scalar_one_or_none()
            if tkt:
                tkt.status = TicketStatus.escalated
                esc.ticket_id = ticket_id

        db.add(esc)
        await record_audit(db, user.id, "refund_requested", "refund", refund.id, {"amount": amount, "escalated": True})
        await record_audit(db, user.id, "refund_escalated", "escalation", None, {"order_id": order_id, "amount": amount})
        await db.commit()
        await db.refresh(refund)
        logger.info({"event": "refund_escalated", "order_id": order_id, "amount": amount, "user_id": user.id})
        return refund

    # 8. Auto-process (amount ≤ limit)
    refund = Refund(
        order_id=order_id,
        ticket_id=ticket_id,
        amount=amount,
        reason=reason,
        status=RefundStatus.pending_review,  # will update to processed on success
        requested_by=user.id,
        idempotency_key=idempotency_key,
    )
    db.add(refund)
    await db.flush()

    try:
        txn_ref = await process_payment_refund(order_id, amount, reason)
        refund.status = RefundStatus.processed
        await record_audit(db, user.id, "refund_requested", "refund", refund.id, {"amount": amount})
        await record_audit(db, user.id, "refund_processed", "refund", refund.id, {"txn_ref": txn_ref})
        await db.commit()
        await db.refresh(refund)
        logger.info({"event": "refund_processed", "refund_id": refund.id, "txn_ref": txn_ref})
        return refund
    except (PaymentError, Exception) as exc:
        await db.rollback()
        logger.error({"event": "refund_payment_failed", "order_id": order_id, "error": str(exc)})
        raise HTTPException(502, detail={"code": "PAYMENT_ERROR", "message": "Payment processing failed. Please try again."})


def _get_or_create_system_ticket_id(user_id: int) -> int:
    """Placeholder – escalations from agent always pass a real ticket_id."""
    return 0


async def handle_escalation_decision(
    db: AsyncSession,
    escalation_id: int,
    decision: str,
    internal_note: str,
    reviewer: User,
) -> Escalation:
    from app.models import EscalationDecision
    res = await db.execute(select(Escalation).where(Escalation.id == escalation_id))
    esc = res.scalar_one_or_none()
    if not esc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Escalation not found"})

    esc.decision = decision
    esc.internal_note = internal_note

    if esc.refund_id:
        r_res = await db.execute(select(Refund).where(Refund.id == esc.refund_id))
        refund = r_res.scalar_one_or_none()
        if refund:
            refund.reviewed_by = reviewer.id
            if decision == EscalationDecision.approved:
                refund.status = RefundStatus.approved
                await record_audit(db, reviewer.id, "refund_approved", "refund", refund.id, {"escalation_id": escalation_id})
            elif decision == EscalationDecision.rejected:
                refund.status = RefundStatus.rejected
                await record_audit(db, reviewer.id, "refund_rejected", "refund", refund.id, {"escalation_id": escalation_id})

    if esc.ticket_id:
        t_res = await db.execute(select(Ticket).where(Ticket.id == esc.ticket_id))
        tkt = t_res.scalar_one_or_none()
        if tkt:
            if decision in (EscalationDecision.approved, EscalationDecision.rejected):
                tkt.status = TicketStatus.resolved
            elif decision == EscalationDecision.more_info:
                tkt.status = TicketStatus.pending_customer

    await record_audit(db, reviewer.id, f"escalation_{decision}", "escalation", escalation_id, {"note": internal_note})
    await db.commit()
    await db.refresh(esc)
    return esc
