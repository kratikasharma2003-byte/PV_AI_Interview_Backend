from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ChatMessage(BaseModel):
    role: str
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class DoubtRequest(BaseModel):
    question: str = Field(..., min_length=1, description="The student's doubt or question.")
    session_id: Optional[str] = None
    subject: Optional[str] = None

class DoubtResponse(BaseModel):
    success: bool
    answer: str
    session_id: str

class ChatSessionSummary(BaseModel):
    session_id: str
    created_at: datetime
    updated_at: datetime
    title: str

class ChatHistoryResponse(BaseModel):
    success: bool
    sessions: List[ChatSessionSummary]

class ChatSessionDetailResponse(BaseModel):
    success: bool
    session_id: str
    messages: List[ChatMessage]
    created_at: datetime
