import uuid
import time
from typing import Dict, Any

# In-memory session store for active interviews
active_sessions: Dict[str, Dict[str, Any]] = {}


def create_session(mode: str, pressure_mode: bool, difficulty: str) -> str:
    session_id = str(uuid.uuid4())
    active_sessions[session_id] = {
        "mode": mode,
        "pressure_mode": pressure_mode,
        "difficulty": difficulty,
        "question_count": 0,
        "consecutive_good": 0,
        "consecutive_bad": 0,
        "scores": [],
        "current_question_id": None,
        "interruption_pending": False,
        "questions_asked": [],
        "started_at": time.time()
    }
    return session_id


def get_session(session_id: str) -> Dict[str, Any]:
    return active_sessions.get(session_id, {})


def update_session(session_id: str, updates: Dict[str, Any]):
    if session_id in active_sessions:
        active_sessions[session_id].update(updates)


def end_session(session_id: str):
    if session_id in active_sessions:
        del active_sessions[session_id]


def should_trigger_interruption(session_id: str) -> bool:
    import random
    session = get_session(session_id)
    if not session:
        return False
    if not session.get("pressure_mode"):
        return False
    # 30% chance of interruption after 2nd question
    if session.get("question_count", 0) >= 2:
        return random.random() < 0.30
    return False


def adjust_difficulty(session_id: str, new_score: float) -> str:
    session = get_session(session_id)
    if not session:
        return "medium"
    
    current_difficulty = session.get("difficulty", "medium")
    scores = session.get("scores", [])
    scores.append(new_score)
    
    if len(scores) >= 2:
        recent_avg = sum(scores[-2:]) / 2
        
        if recent_avg >= 8.0 and current_difficulty != "hard":
            new_difficulty = "hard" if current_difficulty == "medium" else "medium"
        elif recent_avg <= 4.0 and current_difficulty != "easy":
            new_difficulty = "easy" if current_difficulty == "medium" else "medium"
        else:
            new_difficulty = current_difficulty
    else:
        new_difficulty = current_difficulty
    
    update_session(session_id, {
        "difficulty": new_difficulty,
        "scores": scores
    })
    return new_difficulty


def get_time_limit(pressure_mode: bool, difficulty: str) -> int | None:
    if not pressure_mode:
        return None
    limits = {"easy": 120, "medium": 90, "hard": 60}
    return limits.get(difficulty, 90)
