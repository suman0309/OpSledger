from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.entities import Approval, Refund, Order
from app.services.eligibility import check_eligibility

def request_approval(db: Session, order_id: str, key: str) -> Approval:
    existing = db.query(Approval).filter_by(
        idempotency_key=key
    ).first()

    if existing:
        if existing.order_id != order_id:
            raise ValueError(
                "Idempotency key already belongs to another order"
            )
        return existing

    result = check_eligibility(db, order_id)

    if not result["eligible"]:
        raise ValueError(result["reason"])

    approval = Approval(
        order_id=order_id,
        amount_paise=result["amount_paise"],
        idempotency_key=key
    )

    db.add(approval)
    db.commit()
    db.refresh(approval)

    return approval

def execute_refund(
    db: Session,
    order_id: str,
    approval_id: int,
    key: str
) -> Refund:

    # 1. Check whether this exact request was already processed
    existing = db.query(Refund).filter_by(
        idempotency_key=key
    ).first()

    if existing:
        if existing.order_id != order_id:
            raise ValueError(
                "Idempotency key belongs to another order"
            )
        return existing

    # 2. Validate approval
    approval = db.get(Approval, approval_id)

    if (
        not approval
        or approval.order_id != order_id
        or approval.idempotency_key != key
    ):
        raise ValueError("Valid approval not found")

    if approval.status != "pending":
        raise ValueError("Approval is not pending")

    # 3. Recheck eligibility
    result = check_eligibility(db, order_id)

    if not result["eligible"]:
        raise ValueError(result["reason"])

    # 4. Check whether order was already refunded
    existing_order_refund = db.query(Refund).filter_by(
        order_id=order_id
    ).first()

    if existing_order_refund:
        raise ValueError("Order has already been refunded")

    # 5. Create refund and update approval together
    refund = Refund(
        order_id=order_id,
        amount_paise=result["amount_paise"],
        idempotency_key=key,
        status="succeeded"
    )

    approval.status = "approved"
    db.add(refund)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        # Check whether another identical request won the race
        existing = db.query(Refund).filter_by(
            idempotency_key=key
        ).first()

        if existing and existing.order_id == order_id:
            return existing

        raise ValueError(
            "Refund already exists or request conflicts"
        )

    db.refresh(refund)
    return refund
