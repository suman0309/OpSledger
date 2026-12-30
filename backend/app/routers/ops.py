from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.entities import Order, Refund, Approval
from app.schemas.refunds import EligibilityRequest, ApprovalRequest, RefundRequest
from app.services.eligibility import check_eligibility
from app.services.refunds import request_approval, execute_refund

router = APIRouter(prefix="/api", tags=["operations"])

@router.get("/orders")
def list_orders(db: Session = Depends(get_db)):
    return [{"id": o.id, "item": o.item, "amount_paise": o.amount_paise, "delivered": o.delivered,
             "refund_status": (db.query(Refund).filter_by(order_id=o.id).first().status
                               if db.query(Refund).filter_by(order_id=o.id).first() else "none")}
            for o in db.query(Order).all()]

@router.post("/eligibility")
def eligibility(body: EligibilityRequest, db: Session = Depends(get_db)):
    return check_eligibility(db, body.order_id)

@router.post("/approvals")
def create_approval(body: ApprovalRequest, db: Session = Depends(get_db)):
    try:
        a = request_approval(db, body.order_id, body.idempotency_key)
        return {"approval_id": a.id, "status": a.status, "amount_paise": a.amount_paise}
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/refunds")
def refund(body: RefundRequest, db: Session = Depends(get_db)):
    try:
        r = execute_refund(db, body.order_id, body.approval_id, body.idempotency_key)
        return {"refund_id": r.id, "order_id": r.order_id, "amount_paise": r.amount_paise, "status": r.status}
    except ValueError as e:
        raise HTTPException(400, str(e))
