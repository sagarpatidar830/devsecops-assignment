# API Reference

Swagger UI: `http://localhost:8000/docs`

## Endpoints

| Method | Path | Auth | Roles | Description |
|--------|------|------|-------|-------------|
| POST | `/auth/register` | No | — | Register new customer |
| POST | `/auth/login` | No | — | Login, returns JWT |
| GET | `/auth/me` | Bearer | Any | Get current user |
| GET | `/orders` | Bearer | customer | List own orders |
| GET | `/orders/{id}` | Bearer | customer | Get own order (404 if other's) |
| POST | `/tickets` | Bearer | Any | Create ticket |
| GET | `/tickets` | Bearer | Any | List tickets (customers see own; staff see all; filters: status, priority, category, search) |
| GET | `/tickets/{id}` | Bearer | Any | Get ticket (404 for other customer's) |
| PATCH | `/tickets/{id}/status` | Bearer | agent/admin | Update ticket status |
| GET | `/tickets/{id}/messages` | Bearer | Any | List messages |
| POST | `/tickets/{id}/messages` | Bearer | Any | Add message |
| POST | `/tickets/{id}/chat` | Bearer | customer | AI agent chat endpoint |
| GET | `/refunds` | Bearer | Any | List refunds (customers see own) |
| GET | `/refunds/{id}` | Bearer | Any | Get refund |
| POST | `/refunds` | Bearer | customer | Request refund (business rules enforced) |
| GET | `/escalations` | Bearer | agent/admin | List escalations |
| GET | `/escalations/{id}` | Bearer | agent/admin | Get escalation |
| POST | `/escalations/{id}/decision` | Bearer | agent/admin | Approve/reject/more-info escalation |
| GET | `/health` | No | — | Health check |

## Error Format

All errors return:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message"
  }
}
```

## Common Error Codes

| Code | HTTP | Description |
|------|------|-------------|
| `INVALID_TOKEN` | 401 | JWT missing, invalid, or expired |
| `FORBIDDEN` | 403 | Insufficient role |
| `NOT_FOUND` | 404 | Resource not found or belongs to another user |
| `EMAIL_EXISTS` | 409 | Email already registered |
| `WINDOW_EXPIRED` | 400 | Return window (7 days) has passed |
| `NOT_DELIVERED` | 400 | Order not yet delivered |
| `AMOUNT_EXCEEDS_AVAILABLE` | 400 | Refund amount > available balance |
| `REFUND_EXISTS` | 409 | Active refund already exists for order |
| `PAYMENT_ERROR` | 502 | Payment gateway failed (no refund created) |
| `VALIDATION_ERROR` | 422 | Request body validation failed |

## Refund Business Rules (enforced server-side)

1. Order must belong to the authenticated customer
2. Order status must be `delivered`
3. Delivery date must be within `RETURN_WINDOW_DAYS` (default: 7)
4. Amount ≤ order total minus already-refunded amount
5. No active refund already exists for the order
6. Same idempotency key → same refund record returned (never duplicated)
7. Amount > `REFUND_AUTO_LIMIT` (₹5,000) → `pending_review` + escalation created, never auto-processed
