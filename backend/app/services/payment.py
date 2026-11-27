"""Mock payment service – no network calls."""
import logging

logger = logging.getLogger(__name__)


class PaymentError(Exception):
    pass


async def process_payment_refund(order_id: int, amount: float, reason: str) -> str:
    """Simulate a payment gateway refund. Returns a transaction reference."""
    logger.info({"event": "mock_payment_refund", "order_id": order_id, "amount": amount})
    # In production this would call Stripe/Razorpay/etc.
    return f"TXN-{order_id}-{int(amount)}"
