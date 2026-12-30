from pydantic import BaseModel, Field

class EligibilityRequest(BaseModel):
    order_id: str = Field(min_length=3, max_length=30)

class RefundRequest(BaseModel):
    order_id: str
    approval_id: int
    idempotency_key: str = Field(min_length=12, max_length=100)

class ApprovalRequest(BaseModel):
    order_id: str
    idempotency_key: str = Field(min_length=12, max_length=100)
