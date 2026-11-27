"""
AI Agent: tool-calling loop. Runs server-side.
user_id always from auth session, never from LLM args.
"""
import logging
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException

from app.models import User, Ticket, Message, Order, Escalation, SenderType, TicketStatus, TicketPriority
from app.services.llm import (
    get_llm_client, TOOLS_SCHEMA, SYSTEM_PROMPT,
    TOOL_GET_ORDER, TOOL_SEARCH_POLICY, TOOL_PROCESS_REFUND, TOOL_ESCALATE,
    _make_tool_result_message,
)
from app.services.rag import search_policy
from app.services.refund_service import request_refund

logger = logging.getLogger(__name__)
MAX_TOOL_STEPS = 4


async def run_agent(db: AsyncSession, ticket_id: int, user: User, user_message: str) -> list[Message]:
    """Persist user message, run agent loop, persist reply, return all new messages."""

    # Persist customer message
    cust_msg = Message(ticket_id=ticket_id, sender_type=SenderType.customer, content=user_message)
    db.add(cust_msg)
    await db.flush()

    # Load full history for multi-turn context
    res = await db.execute(select(Message).where(Message.ticket_id == ticket_id).order_by(Message.created_at))
    all_msgs = res.scalars().all()

    # Build LLM message list
    llm_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in all_msgs:
        if m.sender_type == SenderType.customer:
            llm_messages.append({"role": "user", "content": m.content})
        elif m.sender_type in (SenderType.agent, SenderType.system):
            llm_messages.append({"role": "assistant", "content": m.content})
        # staff messages treated as system context
        elif m.sender_type == SenderType.staff:
            llm_messages.append({"role": "system", "content": f"[Staff note]: {m.content}"})

    llm = get_llm_client()
    reply_content: str | None = None
    new_messages: list[Message] = [cust_msg]
    tool_steps = 0
    error_occurred = False

    while tool_steps < MAX_TOOL_STEPS:
        try:
            response = await llm.complete(llm_messages, TOOLS_SCHEMA)
        except Exception as e:
            logger.error({"event": "llm_error", "error": str(e)})
            error_occurred = True
            break

        if response.get("tool_call") is None:
            reply_content = response.get("content") or "I'm here to help! Is there anything else I can assist you with?"
            break

        tool_call = response["tool_call"]
        tool_name = tool_call["name"]
        tool_args = tool_call.get("args", {})

        # Inject real ticket_id for escalate tool
        if tool_name == TOOL_ESCALATE:
            tool_args["ticket_id"] = ticket_id

        logger.info({"event": "agent_tool_call", "tool": tool_name, "ticket_id": ticket_id})

        try:
            tool_result = await _execute_tool(db, user, ticket_id, tool_name, tool_args)
            llm_messages.append(_make_tool_result_message(tool_name, tool_result))
            tool_steps += 1
            # If tool returned a terminal message (refund outcome), use it as reply
            if tool_name in (TOOL_PROCESS_REFUND, TOOL_ESCALATE):
                reply_content = tool_result
                break
        except HTTPException as he:
            msg = he.detail.get("message", str(he.detail)) if isinstance(he.detail, dict) else str(he.detail)
            code = he.detail.get("code", "") if isinstance(he.detail, dict) else ""
            llm_messages.append(_make_tool_result_message(tool_name, f"Error: {msg}"))
            tool_steps += 1
            # For business-rule 4xx errors, craft a user-facing reply and stop
            if he.status_code < 500:
                if code == "WINDOW_EXPIRED":
                    reply_content = f"I'm sorry, but I'm unable to process a refund. {msg}. Our return policy allows returns within 7 days of delivery. Your order is outside this window."
                elif code == "NOT_DELIVERED":
                    reply_content = f"I'm unable to process a refund because {msg}. Refunds are only available for delivered orders."
                elif code == "AMOUNT_EXCEEDS_AVAILABLE":
                    reply_content = f"I'm unable to process this refund. {msg}"
                elif code == "REFUND_EXISTS":
                    reply_content = f"A refund is already in progress for this order. {msg}"
                else:
                    reply_content = f"I'm unable to process this request: {msg}"
                break
            error_occurred = True
        except Exception as e:
            logger.error({"event": "tool_error", "tool": tool_name, "error": str(e)})
            llm_messages.append(_make_tool_result_message(tool_name, f"Tool execution failed: {str(e)}"))
            tool_steps += 1
            error_occurred = True

        if error_occurred:
            break

    if error_occurred and not reply_content:
        reply_content = "I'm sorry, I encountered an issue processing your request. I've noted the problem and a human agent has been notified. Please try again later or wait for staff to follow up."
        # Try to escalate
        try:
            await _escalate(db, ticket_id, "Agent encountered an error while processing customer request", TicketPriority.medium)
        except Exception:
            pass

    if not reply_content:
        reply_content = "I've processed your request. Is there anything else I can help you with?"

    # Persist agent reply
    agent_msg = Message(ticket_id=ticket_id, sender_type=SenderType.agent, content=reply_content)
    db.add(agent_msg)
    await db.commit()
    await db.refresh(cust_msg)
    await db.refresh(agent_msg)
    new_messages.append(agent_msg)
    return new_messages


async def _execute_tool(db: AsyncSession, user: User, ticket_id: int, tool_name: str, args: dict) -> str:
    if tool_name == TOOL_GET_ORDER:
        return await _get_order_details(db, user, int(args["order_id"]))
    elif tool_name == TOOL_SEARCH_POLICY:
        return search_policy(str(args.get("category", "general")))
    elif tool_name == TOOL_PROCESS_REFUND:
        return await _process_refund(db, user, ticket_id, args)
    elif tool_name == TOOL_ESCALATE:
        priority = args.get("priority", "medium")
        if priority not in ("low", "medium", "high", "urgent"):
            priority = "medium"
        return await _escalate(db, ticket_id, str(args.get("summary", "Customer request")), TicketPriority(priority))
    else:
        return f"Unknown tool: {tool_name}"


async def _get_order_details(db: AsyncSession, user: User, order_id: int) -> str:
    res = await db.execute(select(Order).where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order or order.customer_id != user.id:
        return "Order not found. Please check the order ID."
    return (
        f"Order #{order.id}: status={order.status.value}, category={order.category}, "
        f"total_amount={order.total_amount}, delivery_date={order.delivery_date}, "
        f"items={order.items}"
    )


async def _process_refund(db: AsyncSession, user: User, ticket_id: int, args: dict) -> str:
    order_id = int(args["order_id"])
    amount = float(args["amount"])
    reason = str(args.get("reason", "Customer request via chat"))
    idempotency_key = f"chat-{ticket_id}-{order_id}-{uuid.uuid4().hex[:8]}"

    try:
        refund = await request_refund(
            db=db, user=user, order_id=order_id,
            amount=amount, reason=reason,
            idempotency_key=idempotency_key, ticket_id=ticket_id,
        )
        if refund.status.value == "processed":
            return f"Refund of ₹{refund.amount:.2f} has been processed successfully. Refund ID: {refund.id}. It will appear in 5-7 business days."
        elif refund.status.value == "pending_review":
            return f"Your refund of ₹{refund.amount:.2f} has been submitted for review (Refund ID: {refund.id}). Our team will respond within 2-3 business days."
        else:
            return f"Refund status: {refund.status.value}. Refund ID: {refund.id}."
    except HTTPException as he:
        detail = he.detail if isinstance(he.detail, dict) else {"message": str(he.detail)}
        code = detail.get("code", "ERROR")
        msg = detail.get("message", "Unknown error")
        if code == "WINDOW_EXPIRED":
            return f"I'm sorry, but the return window has expired. {msg}. Per our policy, returns must be initiated within 7 days of delivery."
        elif code == "NOT_DELIVERED":
            return f"Refunds can only be processed for delivered orders. {msg}"
        elif code == "AMOUNT_EXCEEDS_AVAILABLE":
            return f"The requested amount exceeds what's available for refund. {msg}"
        elif code == "REFUND_EXISTS":
            return f"A refund is already in progress for this order. {msg}"
        else:
            raise  # re-raise for the loop to handle as error


async def _escalate(db: AsyncSession, ticket_id: int, summary: str, priority: TicketPriority) -> str:
    # Update ticket status
    res = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = res.scalar_one_or_none()
    if ticket:
        ticket.status = TicketStatus.escalated

    esc = Escalation(
        ticket_id=ticket_id,
        summary=summary,
        priority=priority,
    )
    db.add(esc)
    await db.flush()
    return f"Your request has been escalated to our support team (Escalation ID: {esc.id}). A staff member will follow up with you shortly."
