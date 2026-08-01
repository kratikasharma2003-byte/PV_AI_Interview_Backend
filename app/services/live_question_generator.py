from app.services.ai_client import get_ai_client
from app.services.prompt_builder import PromptBuilderService

class LiveQuestionGeneratorService:
    @staticmethod
    async def generate_first_question(exam: str, candidate_name: str, subject: str, difficulty: str, stage: str, language: str) -> str:
        client, model = get_ai_client()
            
        prompt = PromptBuilderService.build_interviewer_prompt(
            exam=exam,
            candidate_name=candidate_name,
            subject=subject,
            difficulty=difficulty,
            stage=stage,
            language=language
        )
        
        response = await client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": prompt}],
            temperature=0.7
        )
        
        return response.choices[0].message.content.strip()

    @staticmethod
    async def generate_followup_question(exam: str, candidate_name: str, subject: str, difficulty: str, stage: str, language: str, profile: dict, conversation_history: list) -> dict:
        client, model = get_ai_client()
            
        prompt = PromptBuilderService.build_followup_prompt(
            exam=exam,
            candidate_name=candidate_name,
            subject=subject,
            difficulty=difficulty,
            stage=stage,
            language=language,
            memory=profile,
            conversation_history=conversation_history
        )
        
        response = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[{"role": "system", "content": prompt}],
            temperature=0.7
        )
        
        import json
        result = response.choices[0].message.content.strip()
        try:
            return json.loads(result)
        except Exception:
            return {
                "question": result,
                "topic": "General",
                "follow_up_reason": "Fallback parsing error"
            }
