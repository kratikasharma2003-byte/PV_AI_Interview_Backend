from fastapi import APIRouter, HTTPException, UploadFile, File
import time
import uuid
from app.schemas.live_interview import (
    LiveInterviewStartRequest,
    LiveInterviewStartResponse,
    LiveInterviewAnswerRequest,
    LiveInterviewAnswerResponse,
    VoiceStateResponse,
    LiveInterviewSessionDB
)
from app.services.interview_engine import InterviewEngineService
from app.services.voice_orchestrator import VoiceOrchestrator
from app.services.openai_tts_provider import OpenAITTSProvider
from app.services.local_audio_storage import LocalAudioStorage
from app.core.database import get_db

import logging
logger = logging.getLogger("backend_initialization")
logger.setLevel(logging.INFO)

router = APIRouter(prefix="/api/live-interview", tags=["Live Interview"])

@router.post("/start", response_model=LiveInterviewStartResponse)
async def start_live_interview(request: LiveInterviewStartRequest):
    try:
        # Check and log missing fields
        missing_fields = []
        if not request.candidate_name: missing_fields.append("candidate_name")
        if not request.exam: missing_fields.append("exam")
        if not request.subject: missing_fields.append("subject")
        if not request.language: missing_fields.append("language")
        
        if missing_fields:
            logger.warning(f"Frontend is missing the following fields in /start request: {', '.join(missing_fields)}")
            
        logger.info("[Verification] 🚀 Interview Started")
        logger.info(f"[Verification] 📝 Selected Exam : {request.exam or 'Unknown'}")
        logger.info(f"[Verification] 📚 Selected Subject : {request.subject or 'Unknown'}")
        logger.info(f"[Verification] 🗣️ Interview Language : {request.language or 'English'}")
        
        result = await InterviewEngineService.start_session(
            candidate_name=request.candidate_name or "Unknown",
            candidate_email=request.candidate_email,
            exam=request.exam or "Unknown",
            subject=request.subject or "Unknown",
            language=request.language or "English",
            difficulty=request.difficulty or "Medium",
            interview_mode=request.interview_mode or "Voice",
            duration=request.duration or 20,
            keywords=getattr(request, "keywords", None)
        )
        logger.info(f"[Verification] 💬 Generated Question : {result['first_question']}")
        
        # Generate TTS for first question
        logger.info("TTS Generation: Synthesizing first question audio with Piper TTS...")
        
        from app.services.piper_tts_service import PiperTTSService
        tts_result = PiperTTSService.generate_speech(text=result["first_question"], language=result.get("language", "English"))
        tts_filename = tts_result["filename"]
        
        logger.info(f"[Verification] 🔊 Generated WAV : {tts_filename}")
        
        result["audio_url"] = f"/audio/{tts_filename}"
        logger.info(f"[Verification] 📤 Returned audio_url : {result['audio_url']}")
        logger.info(f"Final API Response: Returning active session {result['session_id']}")
        return LiveInterviewStartResponse(**result)
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Initialization Failed: {error_msg}")
        
        # If the error is already a JSON string from our providers, parse it. Otherwise wrap it.
        if "StructuredError" in error_msg or "TTS_FAILURE" in error_msg or "CONFIG_ERROR" in error_msg:
            raise HTTPException(status_code=500, detail=error_msg)
            
        raise HTTPException(status_code=500, detail={"code": "INITIALIZATION_FAILED", "message": error_msg, "retry": True})

@router.post("/answer", response_model=LiveInterviewAnswerResponse)
async def submit_live_answer(request: LiveInterviewAnswerRequest):
    try:
        result = await InterviewEngineService.process_answer(
            session_id=request.session_id,
            answer_text=request.answer_text,
            timing=request.timing
        )
        
        # Generate TTS for the next question
        db = get_db()
        session = await db["live_interview_sessions"].find_one({"session_id": request.session_id})
        lang = session.get("language", "English") if session else "English"
        
        from app.services.piper_tts_service import PiperTTSService
        tts_result = PiperTTSService.generate_speech(text=result["next_question"], language=lang)
        tts_filename = tts_result["filename"]
        result["audio_url"] = f"/audio/{tts_filename}"
        
        return LiveInterviewAnswerResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/session/{session_id}/voice", response_model=VoiceStateResponse)
async def process_voice_answer(session_id: str, file: UploadFile = File(...)):
    """
    Process a voice answer for an active interview session.
    """
    try:
        response = await VoiceOrchestrator.process_voice_turn(
            session_id=session_id,
            audio_stream=file.file,
            filename=file.filename,
            mime_type=file.content_type
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/resume/{session_id}")
async def resume_session(session_id: str):
    db = get_db()
    session = await db["live_interview_sessions"].find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    return LiveInterviewSessionDB(**session).model_dump()

@router.get("/status/{session_id}")
async def get_session_status(session_id: str):
    db = get_db()
    session = await db["live_interview_sessions"].find_one({"session_id": session_id}, {"status": 1, "current_stage": 1, "retries": 1})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    return {
        "status": session.get("status", "active"),
        "current_stage": session.get("current_stage"),
        "retries": session.get("retries", 0)
    }

@router.post("/timeout/{session_id}")
async def timeout_interview(session_id: str):
    """
    Called when the interview timer expires or the candidate fails to respond.
    Marks session as timed_out and generates a final performance report.
    """
    import datetime
    db = get_db()
    session = await db["live_interview_sessions"].find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.get("status") in ("completed", "timed_out"):
        # Already closed – just return the existing report
        return await _build_report(session)

    # Mark session as timed_out
    completed_at = datetime.datetime.utcnow()
    await db["live_interview_sessions"].update_one(
        {"session_id": session_id},
        {"$set": {
            "status": "timed_out",
            "completed_at": completed_at
        }}
    )

    # Re-fetch updated session
    session = await db["live_interview_sessions"].find_one({"session_id": session_id})
    return await _build_report(session)

@router.get("/report/{session_id}")
async def get_interview_report(session_id: str):
    """
    Returns the final performance report for a completed or timed-out session.
    """
    db = get_db()
    session = await db["live_interview_sessions"].find_one({"session_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return await _build_report(session)

async def _build_report(session: dict) -> dict:
    """Helper – builds a structured performance report from a session document."""
    conversation = session.get("conversation", [])
    metrics = session.get("metrics", {})
    profile = session.get("profile", {})

    total_questions = sum(1 for t in conversation if t.get("role") == "interviewer")
    total_answers   = sum(1 for t in conversation if t.get("role") == "candidate")

    # Compute overall score as average of available metric values (0-100)
    metric_values = [v for v in metrics.values() if isinstance(v, (int, float))]
    overall_score = round(sum(metric_values) / len(metric_values)) if metric_values else 0

    stages_covered = list({t.get("stage", "Unknown") for t in conversation if t.get("role") == "interviewer"})

    return {
        "session_id": session.get("session_id"),
        "candidate_name": session.get("candidate_name", "Candidate"),
        "exam": session.get("exam", ""),
        "subject": session.get("subject", ""),
        "language": session.get("language", "English"),
        "status": session.get("status", "completed"),
        "completed_at": str(session.get("completed_at", "")),
        "total_questions_asked": total_questions,
        "total_answers_given": total_answers,
        "stages_covered": stages_covered,
        "overall_score": overall_score,
        "metrics": metrics,
        "profile": profile,
        "conversation_length": len(conversation),
        "strengths": profile.get("strengths", []),
        "weaknesses": profile.get("weaknesses", []),
        "communication_level": profile.get("communication_level", "Unknown"),
        "confidence_level": profile.get("confidence_level", "Unknown"),
    }
