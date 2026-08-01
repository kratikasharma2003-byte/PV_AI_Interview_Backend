import uuid
from app.core.database import get_db
from app.schemas.live_interview import LiveInterviewSessionDB, ConversationTurn, CandidateProfile, InterviewMetrics, TimingMetadata
from app.services.session_manager import SessionManagerService
from app.services.candidate_profile_service import CandidateProfileService
from app.services.live_question_generator import LiveQuestionGeneratorService
from app.services.interview_stage_service import InterviewStageService
from app.services.difficulty_service import DifficultyService

def match_keywords_to_exam_subject(text: str) -> tuple[str, str] | None:
    if not text:
        return None
        
    query = text.lower()
    
    # Hindi/English mapping keywords
    if any(k in query for k in ["special", "special educator", "special education", "विशेष", "विकलांग"]):
        return "KVS/NVS Special Educator", "Special Education"
        
    if any(k in query for k in ["pedagogy", "cdp", "child development", "शिक्षणशास्त्र", "बाल विकास"]):
        return "KVS PRT", "Child Development & Pedagogy (CDP)"
        
    if any(k in query for k in ["physics", "भौतिक"]):
        return "KVS PGT", "Physics"
        
    if any(k in query for k in ["chemistry", "रसायन"]):
        return "KVS PGT", "Chemistry"
        
    if any(k in query for k in ["biology", "जीव"]):
        return "KVS PGT", "Biology"
        
    if any(k in query for k in ["history", "इतिहास"]):
        return "KVS PGT", "History"
        
    if any(k in query for k in ["geography", "भूगोल"]):
        return "KVS PGT", "Geography"
        
    if any(k in query for k in ["commerce", "वाणिज्य"]):
        return "KVS PGT", "Commerce"
        
    if any(k in query for k in ["economics", "अर्थशास्त्र"]):
        return "KVS PGT", "Economics"
        
    if any(k in query for k in ["sociology", "समाजशास्त्र"]):
        return "KVS PGT", "Sociology"
        
    if any(k in query for k in ["psychology", "मनोविज्ञान"]):
        return "KVS PGT", "Psychology"
        
    if any(k in query for k in ["home science", "गृह विज्ञान"]):
        return "KVS PGT", "Home Science"
        
    if any(k in query for k in ["political science", "राजनीति", "नागरिक शास्त्र"]):
        return "KVS PGT", "Political Science"
        
    if any(k in query for k in ["computer science", "कंप्यूटर विज्ञान"]):
        return "KVS TGT", "Computer Science"
        
    if any(k in query for k in ["computer", "कंप्यूटर"]):
        return "KVS PRT", "Computer"
        
    if any(k in query for k in ["environmental", "evs", "पर्यावरण"]):
        return "KVS PRT", "Environmental Studies (EVS)"
        
    if any(k in query for k in ["social science", "सामाजिक विज्ञान"]):
        return "KVS TGT", "Social Science"
        
    if any(k in query for k in ["science", "विज्ञान"]):
        return "KVS TGT", "Science"
        
    if any(k in query for k in ["sanskrit", "संस्कृत"]):
        return "KVS TGT", "Sanskrit"
        
    if any(k in query for k in ["art", "कला"]):
        return "KVS TGT", "Art Education"
        
    if any(k in query for k in ["physical education", "शारीरिक"]):
        return "KVS TGT", "Physical Education"
        
    if any(k in query for k in ["music", "संगीत"]):
        return "KVS TGT", "Music"
        
    if any(k in query for k in ["math", "maths", "mathematics", "गणित"]):
        return "KVS PGT", "Mathematics"
        
    if any(k in query for k in ["english pedagogy", "अंग्रेजी शिक्षा"]):
        return "KVS PRT", "English Pedagogy"
        
    if any(k in query for k in ["hindi pedagogy", "हिन्दी शिक्षा"]):
        return "KVS PRT", "Hindi Pedagogy"
        
    if any(k in query for k in ["english", "अंग्रेजी"]):
        return "SSC CGL", "English Language"
        
    if any(k in query for k in ["hindi", "हिन्दी"]):
        return "SSC GD", "English/Hindi"
        
    if any(k in query for k in ["reasoning", "तर्कशक्ति"]):
        return "SSC CGL", "Reasoning"
        
    if any(k in query for k in ["quantitative", "aptitude", "योग्यता", "अंकगणित"]):
        return "SSC CGL", "Quantitative Aptitude"
        
    if any(k in query for k in ["general awareness", "gk", "gs", "सामान्य जागरूकता"]):
        return "SSC CGL", "General Awareness"

    # Direct exam checks
    if "cgl" in query:
        return "SSC CGL", "General Awareness"
    if "chsl" in query:
        return "SSC CHSL", "General Awareness"
    if "mts" in query:
        return "SSC MTS", "General Awareness"
    if "gd" in query:
        return "SSC GD", "English/Hindi"
    if "cpo" in query:
        return "SSC CPO", "English Comprehension"
    if "prt" in query:
        return "KVS PRT", "Child Development & Pedagogy (CDP)"
    if "tgt" in query:
        return "KVS TGT", "Science"
    if "pgt" in query:
        return "KVS PGT", "Physics"
        
    return None

class InterviewEngineService:
    @staticmethod
    async def start_session(candidate_name: str, candidate_email: str | None, exam: str, subject: str, language: str, difficulty: str, interview_mode: str, duration: int, keywords: str | None = None) -> dict:
        session_id = str(uuid.uuid4())
        initial_stage = InterviewStageService.get_initial_stage()
        
        # Match keywords to override/set the target exam and subject dynamically
        matched = None
        if keywords:
            matched = match_keywords_to_exam_subject(keywords)
        if not matched and exam:
            matched = match_keywords_to_exam_subject(exam)
        if not matched and subject:
            matched = match_keywords_to_exam_subject(subject)
            
        if matched:
            exam, subject = matched
            import logging
            logging.getLogger("backend_initialization").info(f"Dynamic keyword matching succeeded! Starting interview for Exam: {exam}, Subject: {subject}")
            
        # 1. Generate First Question
        first_question = await LiveQuestionGeneratorService.generate_first_question(
            exam=exam,
            candidate_name=candidate_name,
            subject=subject,
            difficulty=difficulty,
            stage=initial_stage,
            language=language
        )
        
        # 2. Create Session DB Object
        turn = ConversationTurn(
            role="interviewer", 
            content=first_question,
            stage=initial_stage,
            topic="Introduction",
            difficulty=difficulty
        )
        session_db = LiveInterviewSessionDB(
            session_id=session_id,
            candidate_name=candidate_name,
            exam=exam,
            subject=subject,
            language=language,
            current_difficulty=difficulty,
            interview_mode=interview_mode,
            duration=duration,
            current_stage=initial_stage,
            profile=CandidateProfile(name=candidate_name, target_exam=exam, subject=subject),
            metrics=InterviewMetrics(),
            conversation=[turn]
        )
        
        # 3. Save to DB
        await SessionManagerService.create_session(session_db)
        
        from app.services.interview_stage_service import DEFAULT_STAGES
        
        stages_array = [
            {"name": stage, "status": "active" if stage == initial_stage else "pending"}
            for stage in DEFAULT_STAGES
        ]
        
        return {
            "session_id": session_id,
            "status": "active",
            "first_question": first_question,
            "current_stage": initial_stage,
            "candidate": {
                "name": candidate_name, 
                "email": candidate_email or "",
                "exam": exam, 
                "subject": subject, 
                "language": language,
                "mode": interview_mode,
                "difficulty": difficulty,
                "duration": duration
            },
            "stages": stages_array
        }

    @staticmethod
    async def process_answer(session_id: str, answer_text: str, timing: TimingMetadata = None) -> dict:
        # 1. Fetch Session
        session = await SessionManagerService.get_session(session_id)
        if not session:
            raise ValueError("Session not found")
            
        current_stage = session["current_stage"]
        current_difficulty = session["current_difficulty"]
            
        # 2. Store Candidate Answer
        candidate_turn = ConversationTurn(
            role="candidate", 
            content=answer_text,
            stage=current_stage,
            difficulty=current_difficulty,
            timing=timing
        )
        await SessionManagerService.append_conversation_turn(session_id, candidate_turn)
        session["conversation"].append(candidate_turn.model_dump())
        
        # 3. Extract Memory / Evaluate Answer (Can be async later if latency is an issue)
        last_question = ""
        for t in reversed(session["conversation"]):
            if t["role"] == "interviewer":
                last_question = t["content"]
                break
                
        # Parse existing profile and metrics
        current_profile = CandidateProfile(**session.get("profile", {}))
        current_metrics = InterviewMetrics(**session.get("metrics", {}))
        
        evaluation = await CandidateProfileService.evaluate_answer_and_update_profile(
            exam=session["exam"],
            current_profile=current_profile,
            current_metrics=current_metrics,
            stage=current_stage,
            difficulty=current_difficulty,
            last_question=last_question,
            last_answer=answer_text
        )
        
        new_profile = evaluation.get("profile", current_profile.model_dump())
        new_metrics = evaluation.get("metrics", current_metrics.model_dump())
        struggled = evaluation.get("struggled", False)
        
        await SessionManagerService.update_profile_and_metrics(session_id, new_profile, new_metrics)
        session["profile"] = new_profile
        session["metrics"] = new_metrics
        
        # 4. Determine Next Stage and Difficulty
        questions_in_stage = sum(1 for t in session["conversation"] if t["role"] == "interviewer" and t.get("stage") == current_stage)
        
        next_stage = InterviewStageService.determine_next_stage(current_stage, questions_in_stage)
        next_difficulty = DifficultyService.adjust_difficulty(current_difficulty, struggled)
        
        if next_stage != current_stage or next_difficulty != current_difficulty:
            await SessionManagerService.update_stage_and_difficulty(session_id, next_stage, next_difficulty)
            session["current_stage"] = next_stage
            session["current_difficulty"] = next_difficulty

        # 4.5 Check for Completion
        # If the stage hasn't changed but we are at the final stage, and the required questions are met, end it.
        # The prompt said: "If current_stage == 'Closing', return status: 'completed'"
        # Wait, determine_next_stage returns the SAME stage if it's the last one.
        # Let's see if we've asked enough questions in the "Closing" stage.
        if next_stage == "Closing" and sum(1 for t in session["conversation"] if t["role"] == "interviewer" and t.get("stage") == "Closing") >= 1:
            # End of interview
            completion_msg = "Thank you for attending this AI interview. Your interview has been completed successfully. We are now preparing your detailed performance report."
            interviewer_turn = ConversationTurn(
                role="interviewer", 
                content=completion_msg,
                stage="Closing",
                topic="Conclusion",
                difficulty=session["current_difficulty"]
            )
            await SessionManagerService.append_conversation_turn(session_id, interviewer_turn)
            
            # Update session status
            db = get_db()
            await db["live_interview_sessions"].update_one(
                {"session_id": session_id},
                {"$set": {"status": "completed"}}
            )

            return {
                "session_id": session_id,
                "status": "completed",
                "next_question": completion_msg,
                "current_stage": "Closing",
                "current_difficulty": session["current_difficulty"],
                "candidate_profile": CandidateProfile(**session["profile"]),
                "metrics": InterviewMetrics(**session["metrics"]),
                "conversation_length": len(session["conversation"]) // 2 + 1
            }
            
        # 5. Generate Follow-up Question
        next_q_data = await LiveQuestionGeneratorService.generate_followup_question(
            exam=session["exam"],
            candidate_name=session["candidate_name"],
            subject=session["subject"],
            difficulty=session["current_difficulty"],
            stage=session["current_stage"],
            language=session["language"],
            profile=session["profile"],
            conversation_history=session["conversation"][-6:] # Keep context window small
        )
        
        next_question_text = next_q_data.get("question", "")
        next_topic = next_q_data.get("topic", "General")
        follow_up_reason = next_q_data.get("follow_up_reason", "")
        
        # 6. Store AI Question
        interviewer_turn = ConversationTurn(
            role="interviewer", 
            content=next_question_text,
            stage=session["current_stage"],
            topic=next_topic,
            difficulty=session["current_difficulty"],
            follow_up_reason=follow_up_reason
        )
        await SessionManagerService.append_conversation_turn(session_id, interviewer_turn)
        
        return {
            "session_id": session_id,
            "next_question": next_question_text,
            "current_stage": session["current_stage"],
            "current_difficulty": session["current_difficulty"],
            "candidate_profile": CandidateProfile(**session["profile"]),
            "metrics": InterviewMetrics(**session["metrics"]),
            "conversation_length": len(session["conversation"]) // 2 + 1
        }
