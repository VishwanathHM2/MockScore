from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class StartInterviewRequest(BaseModel):
    mode: str  # hr, technical, system_design
    pressure_mode: bool = False
    difficulty: str = "medium"


class StartInterviewResponse(BaseModel):
    session_id: str
    first_question: str
    question_id: int
    time_limit: Optional[int] = None


class SubmitAnswerRequest(BaseModel):
    session_id: str
    question_id: int
    answer_text: str
    time_taken: int = 0


class EvaluationResult(BaseModel):
    score: float
    correctness: float
    clarity: float
    confidence: float
    filler_word_count: int
    filler_words: List[str]
    ai_feedback: str


class SubmitAnswerResponse(BaseModel):
    evaluation: EvaluationResult
    next_question: Optional[str] = None
    next_question_id: Optional[int] = None
    is_interruption: bool = False
    new_difficulty: Optional[str] = None
    time_limit: Optional[int] = None
    interview_complete: bool = False


class InterviewSummary(BaseModel):
    session_id: str
    mode: str
    pressure_mode: bool
    started_at: str
    ended_at: Optional[str]
    total_score: float
    question_count: int
    status: str


class AnswerDetail(BaseModel):
    question_text: str
    answer_text: Optional[str]
    score: float
    correctness: float
    clarity: float
    confidence: float
    filler_word_count: int
    ai_feedback: Optional[str]
    time_taken: int


class InterviewDetail(BaseModel):
    interview: InterviewSummary
    answers: List[AnswerDetail]


class DashboardStats(BaseModel):
    total_interviews: int
    avg_score: float
    best_score: float
    recent_interviews: List[InterviewSummary]
