from fastapi import APIRouter, HTTPException, Depends
from app.doubt_solver.schema import DoubtRequest, DoubtResponse, ChatHistoryResponse, ChatSessionDetailResponse
from app.doubt_solver.service import ask_doubt, get_history, get_session_by_id, delete_session

router = APIRouter(prefix="/ai-tutor/chat", tags=["AI Tutor Doubt Solver"])

def get_current_user():
    return "123456"

@router.post("", response_model=DoubtResponse)
async def ask_doubt_endpoint(request: DoubtRequest, user_id: str = Depends(get_current_user)):
    """Ask a doubt and get AI response"""
    return await ask_doubt(request, user_id)

@router.get("/history", response_model=ChatHistoryResponse)
async def history_endpoint(user_id: str = Depends(get_current_user)):
    """List all chat sessions"""
    return await get_history(user_id)

@router.get("/{session_id}", response_model=ChatSessionDetailResponse)
async def get_session_endpoint(session_id: str, user_id: str = Depends(get_current_user)):
    """Get a complete conversation"""
    session = await get_session_by_id(session_id, user_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@router.delete("/{session_id}")
async def delete_session_endpoint(session_id: str, user_id: str = Depends(get_current_user)):
    """Delete a conversation"""
    deleted = await delete_session(session_id, user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"success": True, "message": "Session deleted"}
