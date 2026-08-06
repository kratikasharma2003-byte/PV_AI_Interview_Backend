import json
from datetime import datetime
from bson import ObjectId
from app.services.ai_client import get_ai_client


async def generate_tasks(data):
    client, model = get_ai_client()
    
    language_instr = "Hindi" if data.language == "hi" else "English"
    
    prompt = f"""
You are an expert AI study coach and educational planner. Create a detailed, actionable 7-day daily study plan for a student preparing for a competitive exam.

Student Profile:
- Goal/Exam: {data.goal}
- Current Level: {data.current_level}
- Daily Study Hours: {data.daily_hours}
- Strong Subjects: {", ".join(data.strong_subjects) if data.strong_subjects else "None"}
- Weak Subjects: {", ".join(data.weak_subjects) if data.weak_subjects else "None"}

Generate exactly 7 tasks (Day 1 to Day 7). Focus heavily on improving weak subjects. Each task must have these FOUR fields:

1. "title": A short, descriptive title (e.g., "Maths – Number System Basics")
2. "weakness": Explain specifically what the student is weak at in this area and WHY it matters for their exam. Be specific and honest.
3. "what_to_study": A clear bullet-point list of the exact topics, formulas, or concepts to cover that day.
4. "how_to_study": Actionable, step-by-step study techniques to follow (e.g., "Start with 10 solved examples, then attempt 20 practice problems, use active recall...").

IMPORTANT RULES:
- Reply in pure JSON format (an array of 7 objects). Do NOT use markdown code blocks.
- ALL text values MUST be written in {language_instr} language.
- Keep "weakness", "what_to_study", and "how_to_study" to 2-4 sentences each. Be clear and concise.

JSON Structure:
[
  {{
    "day": 1,
    "title": "...",
    "weakness": "...",
    "what_to_study": "...",
    "how_to_study": "..."
  }},
  ...
]
"""
    
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=3000,
        )
        
        content = response.choices[0].message.content.strip()
        # Clean markdown code blocks if the LLM accidentally added them
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        tasks = json.loads(content.strip())
        
        # Ensure all tasks have required fields
        for idx, t in enumerate(tasks):
            t["day"] = idx + 1
            t["completed"] = False
            # Ensure backward compat — keep description as fallback
            if "description" not in t:
                t["description"] = t.get("what_to_study", "")
            
        return tasks
    except Exception as e:
        print(f"Error generating tasks: {e}")
        # Fallback tasks if AI generation fails
        return [{
            "day": 1,
            "title": "Error generating plan",
            "weakness": "Could not connect to AI service.",
            "what_to_study": "Please try again later.",
            "how_to_study": "Refresh the page and regenerate your plan.",
            "description": "Please try again later.",
            "completed": False
        }]



async def create_study_plan(db, user_id, data):
    tasks = await generate_tasks(data)

    study_plan = {

        "user_id": user_id,

        "goal": data.goal,

        "current_level": data.current_level,

        "daily_hours": data.daily_hours,

        "target_date": data.target_date,

        "strong_subjects": data.strong_subjects,

        "weak_subjects": data.weak_subjects,

        "tasks": tasks,

        "created_at": datetime.utcnow()

    }

    result = await db.study_plans.insert_one(study_plan)

    study_plan["_id"] = str(result.inserted_id)

    return study_plan


async def get_plan(db, user_id):

    data = await db.study_plans.find_one(

        {

            "user_id": user_id

        }

    )

    if data:

        data["_id"] = str(data["_id"])

    return data


async def complete_task(db, plan_id, day):

    await db.study_plans.update_one(

        {

            "_id": ObjectId(plan_id),

            "tasks.day": day

        },

        {

            "$set": {

                "tasks.$.completed": True

            }

        }

    )

    return {"success": True, "message": "Task marked as completed"}