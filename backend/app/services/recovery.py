
import time

from sqlalchemy.orm import Session

from app.models.entities import Order, Shipment, RecoveryAttempt
from app.services.chaos import is_chaos_enabled

MAX_RETRIES = 3


def simulate_payment_refund(order_id: str, attempt: int):
    """
    Simulated payment provider.
    ORD-1003 times out while Chaos Mode is enabled.
    """

    if is_chaos_enabled() and (
        order_id == "ORD-1003"
        or order_id.startswith("EVAL-CHAOS-")
    ):
        raise TimeoutError(
            f"Payment refund timed out for {order_id} on attempt {attempt}."
        )

    return {
        "status": "succeeded",
        "provider_reference": f"PAY-{order_id}"
    }


def recover_cancelled_shipment(db: Session, order_id: str):
    order = db.get(Order, order_id)

    if not order:
        raise ValueError("Order not found")

    shipment = (
        db.query(Shipment)
        .filter_by(order_id=order_id)
        .first()
    )

    if not shipment:
        raise ValueError("Shipment not found")

    existing = (
        db.query(RecoveryAttempt)
        .filter_by(order_id=order_id)
        .first()
    )

    if existing and existing.status in {"completed", "escalated"}:
        return {
            "status": existing.status,
            "attempts": existing.attempts,
            "message": "Recovery already processed. No new action was taken."
        }

    if existing and existing.status == "compensated":
        return {
            "status": "compensated",
            "message": "Recovery was already compensated."
        }

    if not existing:
        recovery = RecoveryAttempt(
            order_id=order_id,
            scenario="shipment_cancel_refund_timeout",
            status="started",
            attempts=0,
            details="Shipment cancellation initiated."
        )
        db.add(recovery)
    else:
        recovery = existing

    shipment.status = "cancelled"
    db.commit()

    for attempt in range(1, MAX_RETRIES + 1):
        recovery.attempts = attempt
        recovery.status = "retrying"
        recovery.details = f"Refund attempt {attempt} started."
        db.commit()

        try:
            result = simulate_payment_refund(order_id, attempt)

            recovery.status = "completed"
            recovery.details = (
                f"Refund provider confirmed success: "
                f"{result['provider_reference']}"
            )
            db.commit()

            return {
                "status": "completed",
                "attempts": attempt,
                "message": "Refund completed successfully."
            }

        except TimeoutError as exc:
            recovery.details = str(exc)
            db.commit()

            if attempt < MAX_RETRIES:
                time.sleep(0.5 * attempt)

    # Provider outcome is unknown. Do not assume refund failure.
    # Keep shipment cancellation pending and escalate for reconciliation.
    recovery.status = "escalated"
    recovery.details = (
        "Refund provider timed out after all retries. "
        "Payment outcome is unknown. Human reconciliation required. "
        "Shipment remains cancelled pending review."
    )

    db.commit()

    return {
        "status": "escalated",
        "attempts": MAX_RETRIES,
        "message": (
            "Refund outcome is unknown after all retries. "
            "Shipment remains cancelled pending human review."
        )
    }
