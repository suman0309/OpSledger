
from pydantic import BaseModel, Field


class AgentChatRequest(BaseModel):
    conversation_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=2000)


class AgentChatResponse(BaseModel):
    conversation_id: str
    reply: str
    pending_approval: dict | None = None


class RefundPrepareRequest(BaseModel):
    order_id: str = Field(min_length=3, max_length=30)


class RefundConfirmRequest(BaseModel):
    order_id: str
    approval_id: int
    idempotency_key: str = Field(min_length=12, max_length=100)
    confirmed: bool