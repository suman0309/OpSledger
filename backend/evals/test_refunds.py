
from datetime import date, timedelta

from app.database import SessionLocal
from app.models.entities import Account, Order, Refund
from app.services.eligibility import check_eligibility

from app.services.refunds import request_approval, execute_refund

from uuid import uuid4

from app.models.entities import Approval

def test_unknown_account_tier_is_rejected():
    db = SessionLocal()

    try:
        account = Account(
            name="Evaluation Unknown Tier",
            tier="unknown"
        )
        db.add(account)
        db.flush()

        order = Order(
            id="EVAL-UNKNOWN-01",
            account_id=account.id,
            item="Evaluation Product",
            amount_paise=125000,
            order_date=date.today().isoformat(),
            delivered=True,
            defective=False,
            customer_notes=""
        )
        db.add(order)
        db.commit()

        result = check_eligibility(db, order.id)

        assert result["eligible"] is False
        assert "Account tier cannot be verified" in result["reason"]

    finally:
        db.query(Order).filter_by(
            id="EVAL-UNKNOWN-01"
        ).delete()

        db.query(Account).filter_by(
            name="Evaluation Unknown Tier"
        ).delete()

        db.commit()
        db.close()



def test_eligible_refund_uses_integer_paise():
    db = SessionLocal()

    try:
        account = Account(
            name="Evaluation Standard Account",
            tier="standard"
        )
        db.add(account)
        db.flush()

        order = Order(
            id="EVAL-PAISE-01",
            account_id=account.id,
            item="Evaluation Product",
            amount_paise=112400,
            order_date=date.today().isoformat(),
            delivered=True,
            defective=False,
            customer_notes=""
        )
        db.add(order)
        db.commit()

        result = check_eligibility(db, order.id)

        assert result["eligible"] is True
        assert result["amount_paise"] == 112400
        assert isinstance(result["amount_paise"], int)

    finally:
        db.query(Order).filter_by(
            id="EVAL-PAISE-01"
        ).delete()

        db.query(Account).filter_by(
            name="Evaluation Standard Account"
        ).delete()

        db.commit()
        db.close()

def test_already_refunded_order_is_not_eligible():
    db = SessionLocal()

    try:
        result = check_eligibility(db, "ORD-1002")

        assert result["eligible"] is False
        assert result["reason"] == "This order already has a refund"

    finally:
        db.close()





def test_same_idempotency_key_returns_original_refund():
    db = SessionLocal()

    order_id = f"EVAL-{uuid4().hex[:12]}"
    key = f"eval-key-{uuid4().hex}"

    account = None

    try:
        account = Account(
            name=f"Evaluation Account {uuid4().hex[:8]}",
            tier="standard"
        )
        db.add(account)
        db.flush()

        order = Order(
            id=order_id,
            account_id=account.id,
            item="Idempotency Test Product",
            amount_paise=150000,
            order_date=date.today().isoformat(),
            delivered=True,
            defective=False,
            customer_notes=""
        )

        db.add(order)
        db.commit()

        approval = request_approval(db, order_id, key)

        first_refund = execute_refund(
            db, order_id, approval.id, key
        )

        second_refund = execute_refund(
            db, order_id, approval.id, key
        )

        assert first_refund.id == second_refund.id
        assert first_refund.order_id == order_id
        assert first_refund.amount_paise == 150000

        refund_count = (
            db.query(Refund)
            .filter_by(order_id=order_id)
            .count()
        )

        assert refund_count == 1

    finally:
        db.rollback()

        db.query(Refund).filter_by(order_id=order_id).delete()
        db.query(Approval).filter_by(order_id=order_id).delete()
        db.query(Order).filter_by(id=order_id).delete()

        if account:
            db.query(Account).filter_by(id=account.id).delete()

        db.commit()
        db.close()
