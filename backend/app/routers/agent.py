from fastapi import APIRouter, HTTPException
from app.schemas.agent import AgentChatRequest
from app.services.agent import chat

from app.services.chaos import set_chaos_mode, is_chaos_enabled
from pydantic import BaseModel

from uuid import uuid4
from app.database import get_db
from sqlalchemy.orm import Session
from fastapi import Depends
from app.schemas.agent import RefundPrepareRequest, RefundConfirmRequest
from app.services.refunds import request_approval, execute_refund

from app.services.recovery import recover_cancelled_shipment

router = APIRouter(prefix="/api/agent", tags=["AI Agent"])


class ChaosModeRequest(BaseModel):
    enabled: bool

@router.post("/chat")
def agent_chat(body: AgentChatRequest):
    try:
        return chat(body.conversation_id, body.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/refunds/prepare")
def prepare_refund(
    body: RefundPrepareRequest,
    db: Session = Depends(get_db)
):
    key = str(uuid4())

    try:
        approval = request_approval(db, body.order_id, key)

        return {
            "order_id": body.order_id,
            "approval_id": approval.id,
            "amount_paise": approval.amount_paise,
            "idempotency_key": key,
            "status": "pending",
            "message": "Please confirm before the refund is executed."
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/refunds/confirm")
def confirm_refund(
    body: RefundConfirmRequest,
    db: Session = Depends(get_db)
):
    if body.confirmed is not True:
        raise HTTPException(
            status_code=400,
            detail="Customer confirmation is required."
        )

    try:
        refund = execute_refund(
            db,
            body.order_id,
            body.approval_id,
            body.idempotency_key
        )

        return {
            "refund_id": refund.id,
            "order_id": refund.order_id,
            "amount_paise": refund.amount_paise,
            "status": refund.status
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))





@router.post("/chaos")
def update_chaos_mode(body: ChaosModeRequest):
    return set_chaos_mode(body.enabled)


@router.get("/chaos")
def get_chaos_mode():
    return {"chaos_mode": is_chaos_enabled()}




@router.post("/chaos/recover/{order_id}")
def recover_order(
    order_id: str,
    db: Session = Depends(get_db)
):
    try:
        result = recover_cancelled_shipment(db, order_id)
        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )