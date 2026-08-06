from fastapi import APIRouter
from app.ai_tutor.schema import ChatRequest
from app.ai_tutor.service import ask_doubt

router = APIRouter(prefix="/ai-tutor", tags=["AI Tutor"])


@router.post("/chat")
async def chat(request: ChatRequest):
    return await ask_doubt(request)