from fastapi import APIRouter, Depends

from app.schemas.study_plan import CreateStudyPlan

from app.services.ai_tutor_service import create_study_plan, get_plan, complete_task

from app.core.database import get_db

router = APIRouter()


@router.post("/create-study-plan")
async def create_plan(
        body: CreateStudyPlan,
        db=Depends(get_db),
):

    user_id = "123456"

    result = await create_study_plan(
        db,
        user_id,
        body
    )

    return {
        "success": True,
        "data": result
    }


@router.get("/my-study-plan")
async def my_plan(
        db=Depends(get_db),
):

    user_id = "123456"

    data = await get_plan(
        db,
        user_id
    )

    if not data:
        return {"success": False, "message": "No study plan found"}

    return data


@router.patch("/complete-task/{plan_id}/{day}")
async def mark_complete(
    plan_id: str,
    day: int,
    db=Depends(get_db),
):

    await complete_task(
        db,
        plan_id,
        day
    )

    return {
        "message": "Completed"
    }