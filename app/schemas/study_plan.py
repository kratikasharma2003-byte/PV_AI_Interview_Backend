from pydantic import BaseModel
from typing import List


class CreateStudyPlan(BaseModel):

    goal: str

    current_level: str

    daily_hours: int

    target_date: str

    language: str = "en"

    strong_subjects: List[str]

    weak_subjects: List[str]

    model_config = {
        "json_schema_extra": {
            "example": {
                "goal": "MERN Developer",
                "current_level": "Beginner",
                "daily_hours": 3,
                "target_date": "2026-12-20",
                "language": "en",
                "strong_subjects": ["HTML", "CSS"],
                "weak_subjects": ["Node", "MongoDB"]
            }
        }
    }