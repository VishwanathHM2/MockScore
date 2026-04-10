import aiosqlite
import time
from models.database import DB_PATH
from models.schemas import (
    StartInterviewRequest, StartInterviewResponse,
    SubmitAnswerRequest, SubmitAnswerResponse, EvaluationResult,
    InterviewSummary, InterviewDetail, AnswerDetail, DashboardStats
)
from services.ai_service import (
    generate_question, generate_interruption_question, evaluate_answer
)
from utils.filler_detector import detect_filler_words, calculate_confidence_from_text, calculate_clarity_from_text
from utils.session_manager import (
    create_session, get_session, update_session, end_session,
    should_trigger_interruption, adjust_difficulty, get_time_limit
)
from typing import List


async def start_interview(req: StartInterviewRequest) -> StartInterviewResponse:
    session_id = create_session(req.mode, req.pressure_mode, req.difficulty)
    
    # Insert into DB
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO interviews (session_id, mode, pressure_mode, difficulty)
               VALUES (?, ?, ?, ?)""",
            (session_id, req.mode, int(req.pressure_mode), req.difficulty)
        )
        await db.commit()
    
    # Generate first question
    question_text = await generate_question(req.mode, req.difficulty, [], 0)
    
    # Store question
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO questions (session_id, question_text, question_type, difficulty, order_num)
               VALUES (?, ?, 'main', ?, 0)""",
            (session_id, question_text, req.difficulty)
        )
        question_id = cursor.lastrowid
        await db.commit()
    
    update_session(session_id, {
        "current_question_id": question_id,
        "questions_asked": [question_text],
        "question_count": 1
    })
    
    time_limit = get_time_limit(req.pressure_mode, req.difficulty)
    
    return StartInterviewResponse(
        session_id=session_id,
        first_question=question_text,
        question_id=question_id,
        time_limit=time_limit
    )


async def submit_answer(req: SubmitAnswerRequest) -> SubmitAnswerResponse:
    session = get_session(req.session_id)
    if not session:
        raise ValueError("Session not found or expired.")
    
    # Get the question text
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT question_text, difficulty FROM questions WHERE id = ?",
            (req.question_id,)
        )
        row = await cursor.fetchone()
    
    if not row:
        raise ValueError("Question not found.")
    
    question_text = row["question_text"]
    q_difficulty = row["difficulty"]
    mode = session["mode"]
    
    # Detect filler words (Python logic, not LLM)
    filler_count, filler_list = detect_filler_words(req.answer_text)
    local_clarity = calculate_clarity_from_text(req.answer_text)
    local_confidence = calculate_confidence_from_text(req.answer_text, filler_count)
    
    # AI evaluation
    ai_result = await evaluate_answer(mode, question_text, req.answer_text, q_difficulty)
    
    # Blend AI confidence/clarity with local analysis
    final_clarity = round((ai_result["clarity"] + local_clarity) / 2, 1)
    final_confidence = round((ai_result["confidence"] + local_confidence) / 2, 1)
    
    # Filler word penalty on score
    filler_penalty = min(filler_count * 0.2, 2.0)
    final_score = max(0.0, round(ai_result["score"] - filler_penalty, 1))
    final_correctness = round(ai_result["correctness"], 1)
    
    # Store answer in DB
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO answers 
               (session_id, question_id, answer_text, score, correctness, clarity, confidence,
                filler_word_count, filler_words, ai_feedback, time_taken)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                req.session_id, req.question_id, req.answer_text,
                final_score, final_correctness, final_clarity, final_confidence,
                filler_count, ",".join(filler_list),
                ai_result["feedback"], req.time_taken
            )
        )
        await db.commit()
    
    evaluation = EvaluationResult(
        score=final_score,
        correctness=final_correctness,
        clarity=final_clarity,
        confidence=final_confidence,
        filler_word_count=filler_count,
        filler_words=filler_list,
        ai_feedback=ai_result["feedback"]
    )
    
    # Adjust difficulty (pressure mode)
    new_difficulty = adjust_difficulty(req.session_id, final_score)
    
    q_count = session.get("question_count", 1)
    MAX_QUESTIONS = 8
    
    if q_count >= MAX_QUESTIONS:
        # End interview
        await finish_interview(req.session_id)
        return SubmitAnswerResponse(
            evaluation=evaluation,
            interview_complete=True
        )
    
    # Check for interruption
    is_interruption = should_trigger_interruption(req.session_id)
    next_question_text = None
    next_question_id = None
    
    if is_interruption:
        next_question_text = await generate_interruption_question(
            mode, question_text, req.answer_text
        )
        q_type = "interruption"
    else:
        questions_asked = session.get("questions_asked", [])
        next_question_text = await generate_question(
            mode, new_difficulty, questions_asked, q_count
        )
        q_type = "main"
    
    # Store next question
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO questions (session_id, question_text, question_type, difficulty, order_num)
               VALUES (?, ?, ?, ?, ?)""",
            (req.session_id, next_question_text, q_type, new_difficulty, q_count)
        )
        next_question_id = cursor.lastrowid
        await db.commit()
    
    questions_asked = session.get("questions_asked", [])
    questions_asked.append(next_question_text)
    update_session(req.session_id, {
        "current_question_id": next_question_id,
        "question_count": q_count + 1,
        "questions_asked": questions_asked
    })
    
    time_limit = get_time_limit(session.get("pressure_mode", False), new_difficulty)
    
    return SubmitAnswerResponse(
        evaluation=evaluation,
        next_question=next_question_text,
        next_question_id=next_question_id,
        is_interruption=is_interruption,
        new_difficulty=new_difficulty if new_difficulty != q_difficulty else None,
        time_limit=time_limit,
        interview_complete=False
    )


async def finish_interview(session_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT AVG(score), COUNT(*) FROM answers WHERE session_id = ?",
            (session_id,)
        )
        row = await cursor.fetchone()
        avg_score = row[0] or 0
        q_count = row[1] or 0
        
        await db.execute(
            """UPDATE interviews 
               SET status='completed', ended_at=CURRENT_TIMESTAMP,
                   total_score=?, question_count=?
               WHERE session_id=?""",
            (round(avg_score, 2), q_count, session_id)
        )
        await db.commit()
    end_session(session_id)


async def get_interview_detail(session_id: str) -> InterviewDetail:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        cursor = await db.execute(
            "SELECT * FROM interviews WHERE session_id = ?", (session_id,)
        )
        interview_row = await cursor.fetchone()
        if not interview_row:
            raise ValueError("Interview not found.")
        
        cursor = await db.execute(
            """SELECT q.question_text, a.answer_text, a.score, a.correctness,
                      a.clarity, a.confidence, a.filler_word_count, a.ai_feedback, a.time_taken
               FROM answers a
               JOIN questions q ON a.question_id = q.id
               WHERE a.session_id = ?
               ORDER BY a.id""",
            (session_id,)
        )
        answer_rows = await cursor.fetchall()
    
    interview = InterviewSummary(
        session_id=interview_row["session_id"],
        mode=interview_row["mode"],
        pressure_mode=bool(interview_row["pressure_mode"]),
        started_at=str(interview_row["started_at"]),
        ended_at=str(interview_row["ended_at"]) if interview_row["ended_at"] else None,
        total_score=interview_row["total_score"] or 0,
        question_count=interview_row["question_count"] or 0,
        status=interview_row["status"]
    )
    
    answers = [
        AnswerDetail(
            question_text=r["question_text"],
            answer_text=r["answer_text"],
            score=r["score"] or 0,
            correctness=r["correctness"] or 0,
            clarity=r["clarity"] or 0,
            confidence=r["confidence"] or 0,
            filler_word_count=r["filler_word_count"] or 0,
            ai_feedback=r["ai_feedback"],
            time_taken=r["time_taken"] or 0
        )
        for r in answer_rows
    ]
    
    return InterviewDetail(interview=interview, answers=answers)


async def get_dashboard() -> DashboardStats:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        cursor = await db.execute(
            "SELECT COUNT(*), AVG(total_score), MAX(total_score) FROM interviews WHERE status='completed'"
        )
        stats = await cursor.fetchone()
        
        cursor = await db.execute(
            """SELECT session_id, mode, pressure_mode, started_at, ended_at,
                      total_score, question_count, status
               FROM interviews
               ORDER BY started_at DESC LIMIT 10"""
        )
        recent = await cursor.fetchall()
    
    recent_list = [
        InterviewSummary(
            session_id=r["session_id"],
            mode=r["mode"],
            pressure_mode=bool(r["pressure_mode"]),
            started_at=str(r["started_at"]),
            ended_at=str(r["ended_at"]) if r["ended_at"] else None,
            total_score=r["total_score"] or 0,
            question_count=r["question_count"] or 0,
            status=r["status"]
        )
        for r in recent
    ]
    
    return DashboardStats(
        total_interviews=stats[0] or 0,
        avg_score=round(stats[1] or 0, 2),
        best_score=round(stats[2] or 0, 2),
        recent_interviews=recent_list
    )


async def delete_interview(session_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM answers WHERE session_id = ?", (session_id,))
        await db.execute("DELETE FROM questions WHERE session_id = ?", (session_id,))
        await db.execute("DELETE FROM interviews WHERE session_id = ?", (session_id,))
        await db.commit()

