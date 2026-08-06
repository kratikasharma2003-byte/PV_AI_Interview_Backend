import uuid
from datetime import datetime
from app.doubt_solver.schema import DoubtRequest, DoubtResponse, ChatMessage, ChatHistoryResponse, ChatSessionSummary, ChatSessionDetailResponse
from app.services.ai_client import get_ai_client
from app.doubt_solver.prompt import build_doubt_solver_prompt
from app.core.database import get_db

async def ask_doubt(request: DoubtRequest, user_id: str) -> DoubtResponse:
    db = get_db()
    client, model = get_ai_client()
    
    session_id = request.session_id
    if not session_id:
        session_id = str(uuid.uuid4())
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "title": request.question[:50] + "..." if len(request.question) > 50 else request.question,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "messages": [
                {"role": "system", "content": "You are a 24x7 AI Tutor and Doubt Solver.", "timestamp": datetime.utcnow()}
            ]
        }
        await db["doubt_sessions"].insert_one(session_data)
    else:
        session_data = await db["doubt_sessions"].find_one({"session_id": session_id, "user_id": user_id})
        if not session_data:
            session_data = {
                "session_id": session_id,
                "user_id": user_id,
                "title": request.question[:50] + "..." if len(request.question) > 50 else request.question,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "messages": [
                    {"role": "system", "content": "You are a 24x7 AI Tutor and Doubt Solver.", "timestamp": datetime.utcnow()}
                ]
            }
            await db["doubt_sessions"].insert_one(session_data)
    
    prompt = build_doubt_solver_prompt(request.question, request.subject)
    user_msg = {"role": "user", "content": prompt, "timestamp": datetime.utcnow()}
    
    ai_messages = [{"role": m["role"], "content": m["content"]} for m in session_data["messages"]]
    ai_messages.append({"role": "user", "content": prompt})
    
    response = await client.chat.completions.create(
        model=model,
        messages=ai_messages,
        temperature=0.5,
        max_tokens=1024
    )
    
    answer = response.choices[0].message.content
    ai_msg = {"role": "assistant", "content": answer, "timestamp": datetime.utcnow()}
    
    await db["doubt_sessions"].update_one(
        {"session_id": session_id},
        {
            "$push": {"messages": {"$each": [user_msg, ai_msg]}},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )
    
    return DoubtResponse(
        success=True,
        answer=answer,
        session_id=session_id
    )

async def get_history(user_id: str) -> ChatHistoryResponse:
    db = get_db()
    cursor = db["doubt_sessions"].find({"user_id": user_id}).sort("updated_at", -1)
    sessions = []
    async for doc in cursor:
        sessions.append(ChatSessionSummary(
            session_id=doc["session_id"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            title=doc.get("title", "Chat Session")
        ))
    return ChatHistoryResponse(success=True, sessions=sessions)

async def get_session_by_id(session_id: str, user_id: str) -> ChatSessionDetailResponse:
    db = get_db()
    session = await db["doubt_sessions"].find_one({"session_id": session_id, "user_id": user_id})
    if not session:
        return None
    
    messages = [ChatMessage(**m) for m in session.get("messages", []) if m["role"] != "system"]
    
    return ChatSessionDetailResponse(
        success=True,
        session_id=session_id,
        messages=messages,
        created_at=session["created_at"]
    )

async def delete_session(session_id: str, user_id: str) -> bool:
    db = get_db()
    result = await db["doubt_sessions"].delete_one({"session_id": session_id, "user_id": user_id})
    return result.deleted_count > 0
