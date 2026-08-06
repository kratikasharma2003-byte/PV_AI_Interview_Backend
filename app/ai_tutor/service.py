from app.ai_tutor.schema import ChatRequest
from app.services.ai_client import get_ai_client
from app.ai_tutor.prompt_builder import build_chat_prompt

async def ask_doubt(request: ChatRequest):
    client, model = get_ai_client()
    
    prompt = build_chat_prompt(request.question)
    
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful 24x7 AI Tutor and Doubt Solver."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=1024
    )
    
    answer = response.choices[0].message.content
    
    return {
        "success": True,
        "answer": answer,
        "session_id": request.session_id
    }
