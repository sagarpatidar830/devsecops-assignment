from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, EmailStr, field_validator
from app.models import UserRole, OrderStatus, TicketStatus, TicketPriority, SenderType, RefundStatus, EscalationDecision


# ---- Auth ----
class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---- User ----
class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: UserRole
    created_at: datetime
    model_config = {"from_attributes": True}


# ---- Orders ----
class OrderOut(BaseModel):
    id: int
    customer_id: int
    status: OrderStatus
    delivery_date: Optional[datetime]
    total_amount: float
    category: str
    items: Any
    created_at: datetime
    model_config = {"from_attributes": True}


# ---- Tickets ----
class TicketCreate(BaseModel):
    subject: str
    description: str
    category: str
    order_id: Optional[int] = None
    priority: TicketPriority = TicketPriority.medium


class TicketOut(BaseModel):
    id: int
    customer_id: int
    order_id: Optional[int]
    subject: str
    description: str
    category: str
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
    model_config = {"from_attributes": True}


class TicketStatusUpdate(BaseModel):
    status: TicketStatus


# ---- Messages ----
class MessageCreate(BaseModel):
    content: str


class MessageOut(BaseModel):
    id: int
    ticket_id: int
    sender_type: SenderType
    content: str
    created_at: datetime
    model_config = {"from_attributes": True}


# ---- Refunds ----
class RefundCreate(BaseModel):
    order_id: int
    amount: float
    reason: str
    idempotency_key: str
    ticket_id: Optional[int] = None


class RefundOut(BaseModel):
    id: int
    order_id: int
    ticket_id: Optional[int]
    amount: float
    reason: str
    status: RefundStatus
    requested_by: int
    reviewed_by: Optional[int]
    idempotency_key: str
    created_at: datetime
    model_config = {"from_attributes": True}


# ---- Escalations ----
class EscalationCreate(BaseModel):
    ticket_id: int
    refund_id: Optional[int] = None
    summary: str
    priority: TicketPriority = TicketPriority.medium
    assigned_to: Optional[int] = None


class EscalationOut(BaseModel):
    id: int
    ticket_id: int
    refund_id: Optional[int]
    summary: str
    priority: TicketPriority
    assigned_to: Optional[int]
    decision: EscalationDecision
    internal_note: Optional[str]
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class EscalationDecisionUpdate(BaseModel):
    decision: EscalationDecision
    internal_note: str


# ---- Error ----
class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


# ---- Chat ----
class ChatRequest(BaseModel):
    content: str


class ChatResponse(BaseModel):
    messages: list[MessageOut]
