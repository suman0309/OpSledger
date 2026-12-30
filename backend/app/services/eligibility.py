
from datetime import date

from sqlalchemy.orm import Session

from app.models.entities import Order, Account, Refund

RETURN_WINDOW_DAYS = 30


def check_eligibility(db: Session, order_id: str) -> dict:
    order = db.get(Order, order_id)

    if not order:
        return {
            "eligible": False,
            "reason": "Order not found"
        }

    existing_refund = (
        db.query(Refund)
        .filter_by(order_id=order_id)
        .first()
    )

    if existing_refund:
        return {
            "eligible": False,
            "reason": "This order already has a refund"
        }

    account = db.get(Account, order.account_id)

    if not account or account.tier not in {"standard", "enterprise"}:
        return {
            "eligible": False,
            "reason": "Account tier cannot be verified. Escalation required."
        }

    try:
        age = (
            date.today() - date.fromisoformat(order.order_date)
        ).days
    except (ValueError, TypeError):
        return {
            "eligible": False,
            "reason": "Invalid order date"
        }

    if age < 0:
        return {
            "eligible": False,
            "reason": "Invalid order date"
        }

    if (
        age > RETURN_WINDOW_DAYS
        and not order.defective
        and account.tier != "enterprise"
    ):
        return {
            "eligible": False,
            "reason": "Outside the 30-day return window"
        }

    if not order.delivered and not order.defective:
        return {
            "eligible": False,
            "reason": "Order has not been delivered"
        }

    return {
        "eligible": True,
        "amount_paise": order.amount_paise,
        "reason": "Eligible under current rules"
    }
