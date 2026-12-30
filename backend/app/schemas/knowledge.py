from pydantic import BaseModel, Field

class PolicyQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=10)
