# Automated Tests

## Overview

The test suite lives in [backend/tests/test_all.py](file:///Users/sagarpatedar/devsecops/backend/tests/test_all.py) with shared fixtures in [backend/tests/conftest.py](file:///Users/sagarpatedar/devsecops/backend/tests/conftest.py).
Tests use `pytest`, `pytest-asyncio`, `httpx.AsyncClient` (`ASGITransport`), an isolated SQLite in-memory database (`sqlite+aiosqlite:///:memory:`), and `MockLLM` so they run deterministically with zero external dependencies.

## How to Run

```bash
cd backend
pip install -r requirements.txt
python -m pytest tests/ -v
```

## Test Coverage (15 Tests)

| Test | Scenario Covered |
|---|---|
| `test_unauth_orders_blocked` | Unauthenticated `GET /orders` is blocked |
| `test_unauth_tickets_blocked` | Unauthenticated `GET /tickets` is blocked |
| `test_cross_customer_order_blocked` | Customer reading another customer's order receives `404` |
| `test_cross_customer_ticket_blocked` | Customer reading another customer's ticket receives `404` |
| `test_ticket_and_messages_lifecycle` | Ticket creation, message persistence, and owner retrieval |
| `test_no_order_id_asks_clarification` | Missing order ID in chat asks for clarification with zero refunds created |
| `test_eligible_refund_creates_one_record` | Eligible refund (≤ ₹5,000, within 7 days) creates one `processed` record |
| `test_expired_window_rejected` | Direct refund past 7-day window returns `400 WINDOW_EXPIRED` |
| `test_expired_window_via_chat` | Chat refund past 7-day window explains policy and creates no refund |
| `test_high_value_creates_escalation` | Refund > ₹5,000 creates `pending_review` refund + staff escalation |
| `test_idempotency_duplicate_key` | Duplicate `idempotency_key` returns existing refund without creating a second |
| `test_prompt_injection_blocked` | Prompt injection attempt is blocked and creates zero refunds |
| `test_payment_failure_no_false_success` | Monkeypatched payment failure rolls back DB, returns `502`, no false success |
| `test_mock_llm_no_order_id` | Unit test: `MockLLM` asks for order ID when missing |
| `test_mock_llm_injection_detection` | Unit test: `MockLLM` blocks injection patterns without tool calls |
