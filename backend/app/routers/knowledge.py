from fastapi import APIRouter
from app.schemas.knowledge import PolicyQuestion
from app.services.knowledge import answer_policy_question

router = APIRouter(prefix="/api/policy", tags=["knowledge base"])

@router.post("/ask")
def ask_policy(body: PolicyQuestion):
    return answer_policy_question(body.question, body.top_k)
