from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.database import db_instance

router = APIRouter(prefix="/results", tags=["Results"])


class ResultCreate(BaseModel):
    name: str = Field(..., min_length=1, description="Student name")
    mobile: str = Field(..., min_length=1, description="Mobile number")
    rollNo: str = Field(..., min_length=1, description="Main exam roll number")
    rank: str = Field(..., min_length=1, description="Rank achieved")
    subjectPost: str = Field(..., min_length=1, description="Subject or Post")
    courseJoined: str = Field(..., min_length=1, description="Course joined at PV CLASSES")
    remark: Optional[str] = Field(default="", description="Optional remark")


def _serialize_result(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name", ""),
        "mobile": doc.get("mobile", ""),
        "rollNo": doc.get("rollNo", ""),
        "rank": doc.get("rank", ""),
        "subjectPost": doc.get("subjectPost", ""),
        "courseJoined": doc.get("courseJoined", ""),
        "remark": doc.get("remark", ""),
        "created_at": doc.get("created_at").isoformat() if doc.get("created_at") else None,
    }


def _get_collection():
    if db_instance.db is None:
        raise HTTPException(status_code=503, detail="Database connection is not initialized")
    return db_instance.db["results"]


@router.post("", status_code=201)
async def create_result(payload: ResultCreate):
    collection = _get_collection()
    doc = {
        "name": payload.name.strip(),
        "mobile": payload.mobile.strip(),
        "rollNo": payload.rollNo.strip(),
        "rank": payload.rank.strip(),
        "subjectPost": payload.subjectPost.strip(),
        "courseJoined": payload.courseJoined.strip(),
        "remark": (payload.remark or "").strip(),
        "created_at": datetime.now(timezone.utc),
    }
    res = await collection.insert_one(doc)
    doc["_id"] = res.inserted_id
    return {
        "success": True,
        "message": "Result saved successfully",
        "data": _serialize_result(doc),
    }


@router.get("")
async def list_results(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    collection = _get_collection()
    cursor = collection.find().sort("created_at", -1).skip(skip).limit(limit)
    items = [_serialize_result(doc) async for doc in cursor]
    total = await collection.count_documents({})
    return {
        "success": True,
        "total": total,
        "data": items,
    }


@router.delete("/{result_id}")
async def delete_result(result_id: str):
    collection = _get_collection()
    if not ObjectId.is_valid(result_id):
        raise HTTPException(status_code=400, detail="Invalid result ID")
    res = await collection.delete_one({"_id": ObjectId(result_id)})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Result not found")
    return {"success": True, "message": "Result deleted successfully"}
