from pydantic import BaseModel, Field
from typing import List
from datetime import datetime
from bson import ObjectId


class StudyPlan(BaseModel):

    user_id: str

    goal: str

    current_level: str

    daily_hours: int

    target_date: str

    strong_subjects: List[str]

    weak_subjects: List[str]

    status: str = "ACTIVE"

    created_at: datetime = datetime.utcnow()