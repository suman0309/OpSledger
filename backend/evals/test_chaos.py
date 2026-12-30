
from uuid import uuid4
from datetime import date

from app.services.agent import lookup_order
from app.services.chaos import set_chaos_mode
from app.services.recovery import recover_cancelled_shipment
from app.database import SessionLocal
from app.models.entities import (
    RecoveryAttempt,
    Shipment,
    Order,
    Account,
)


def test_temporary_503_recovers_on_retry():
    try:
        set_chaos_mode(True)

        result = lookup_order("ORD-1002")

        assert result["found"] is True
        assert result["retry_attempt"] == 2
        assert result["retry_history"][0]["error"] == "HTTP 503"

    finally:
        set_chaos_mode(False)


def test_refund_timeout_is_escalated_after_bounded_retries():
    db = SessionLocal()
    order_id = f"EVAL-CHAOS-{uuid4().hex[:10]}"
    account = None

    try:
        account = Account(
            name=f"Chaos Evaluation {uuid4().hex[:8]}",
            tier="standard"
        )
        db.add(account)
        db.flush()

        order = Order(
            id=order_id,
            account_id=account.id,
            item="Chaos Evaluation Product",
            amount_paise=150000,
            order_date=date.today().isoformat(),
            delivered=True,
            defective=False,
            customer_notes=""
        )
        db.add(order)
        db.flush()

        shipment = Shipment(
            order_id=order_id,
            status="delivered"
        )
        db.add(shipment)
        db.commit()

        set_chaos_mode(True)

        result = recover_cancelled_shipment(db, order_id)

        assert result["status"] == "escalated"
        assert result["attempts"] == 3

        recovery = (
            db.query(RecoveryAttempt)
            .filter_by(order_id=order_id)
            .first()
        )

        assert recovery is not None
        assert recovery.status == "escalated"
        assert recovery.attempts == 3

        db.refresh(shipment)
        assert shipment.status == "cancelled"

    finally:
        set_chaos_mode(False)

        db.query(RecoveryAttempt).filter_by(
            order_id=order_id
        ).delete()

        db.query(Shipment).filter_by(
            order_id=order_id
        ).delete()

        db.query(Order).filter_by(
            id=order_id
        ).delete()

        if account:
            db.query(Account).filter_by(
                id=account.id
            ).delete()

        db.commit()
        db.close()


def test_escalated_recovery_does_not_repeat():
    db = SessionLocal()
    order_id = f"EVAL-CHAOS-{uuid4().hex[:10]}"
    account = None

    try:
        account = Account(
            name=f"Chaos Repeat Evaluation {uuid4().hex[:8]}",
            tier="standard"
        )
        db.add(account)
        db.flush()

        order = Order(
            id=order_id,
            account_id=account.id,
            item="Chaos Repeat Product",
            amount_paise=150000,
            order_date=date.today().isoformat(),
            delivered=True,
            defective=False,
            customer_notes=""
        )
        db.add(order)
        db.flush()

        shipment = Shipment(
            order_id=order_id,
            status="delivered"
        )
        db.add(shipment)

        recovery = RecoveryAttempt(
            order_id=order_id,
            scenario="shipment_cancel_refund_timeout",
            status="escalated",
            attempts=3,
            details="Payment outcome unknown."
        )
        db.add(recovery)
        db.commit()

        result = recover_cancelled_shipment(db, order_id)

        db.refresh(recovery)

        assert result["status"] == "escalated"
        assert recovery.attempts == 3

    finally:
        db.query(RecoveryAttempt).filter_by(
            order_id=order_id
        ).delete()

        db.query(Shipment).filter_by(
            order_id=order_id
        ).delete()

        db.query(Order).filter_by(
            id=order_id
        ).delete()

        if account:
            db.query(Account).filter_by(
                id=account.id
            ).delete()

        db.commit()
        db.close()
