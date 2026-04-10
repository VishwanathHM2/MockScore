import httpx
import json
import os
from typing import Optional, List

GROK_API_KEY = os.getenv("GROK_API_KEY", "")
GROK_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROK_MODEL = "llama-3.3-70b-versatile"

QUESTION_PROMPTS = {
    "hr": {
        "easy": [
            "Tell me about yourself.",
            "Why do you want to work here?",
            "What are your strengths?",
            "Where do you see yourself in 5 years?"
        ],
        "system": """You are a professional HR interviewer. Generate ONE interview question based on the context.
The question should be conversational, relevant to HR/behavioral topics.
Return ONLY the question text, nothing else. No numbering, no preamble."""
    },
    "technical": {
        "system": """You are a senior software engineer conducting a technical interview.
Generate ONE technical question about DSA (arrays, strings, trees, graphs, sorting, searching, dynamic programming) or programming concepts.
Tailor difficulty based on the level provided.
Return ONLY the question text, nothing else. No numbering, no preamble."""
    },
    "system_design": {
        "system": """You are a principal engineer conducting a system design interview.
Generate ONE system design question appropriate for the difficulty level.
Easy: design a URL shortener, design a parking lot.
Medium: design a chat application, design a news feed.
Hard: design a distributed cache, design Twitter.
Return ONLY the question text, nothing else. No numbering, no preamble."""
    }
}

EVALUATION_SYSTEM = """You are an expert interview evaluator. Evaluate the candidate's answer to the interview question.
Return ONLY a valid JSON object with this exact structure:
{
  "score": <float 0-10>,
  "correctness": <float 0-10>,
  "clarity": <float 0-10>,
  "confidence": <float 0-10>,
  "feedback": "<2-3 sentences of specific, constructive feedback>"
}
score: overall quality (0-10)
correctness: factual/technical accuracy (0-10)
clarity: how well-structured and clear the answer is (0-10)
confidence: how confident and assertive the response sounds (0-10)
Be strict but fair. Short or vague answers should score low."""

INTERRUPTION_SYSTEM = """You are an interviewer adding a follow-up pressure question.
Generate ONE short, pointed follow-up question that challenges or digs deeper into the previous answer.
The question should create mild pressure and test deeper understanding.
Return ONLY the question text, nothing else."""


async def call_grok(system_prompt: str, user_message: str, max_tokens: int = 500) -> str:
    if not GROK_API_KEY:
        raise ValueError("GROK_API_KEY not set. Please add it to your .env file.")
    
    headers = {
        "Authorization": f"Bearer {GROK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": GROK_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(GROK_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


async def generate_question(
    mode: str,
    difficulty: str,
    previous_questions: List[str],
    question_count: int
) -> str:
    prompt_config = QUESTION_PROMPTS.get(mode, QUESTION_PROMPTS["hr"])
    system = prompt_config["system"]
    
    prev_q_text = ""
    if previous_questions:
        prev_q_text = f"\nPrevious questions asked (do NOT repeat these):\n" + "\n".join(f"- {q}" for q in previous_questions[-5:])
    
    user_msg = f"""Mode: {mode.upper()}
Difficulty: {difficulty}
Question number: {question_count + 1}
{prev_q_text}

Generate the next interview question."""
    
    return await call_grok(system, user_msg, max_tokens=200)


async def generate_interruption_question(
    mode: str,
    previous_question: str,
    previous_answer: str
) -> str:
    user_msg = f"""Interview mode: {mode}
Previous question: {previous_question}
Candidate's answer: {previous_answer}

Generate a challenging follow-up interruption question."""
    
    return await call_grok(INTERRUPTION_SYSTEM, user_msg, max_tokens=150)


async def evaluate_answer(
    mode: str,
    question: str,
    answer: str,
    difficulty: str
) -> dict:
    if not answer or len(answer.strip()) < 5:
        return {
            "score": 0.0,
            "correctness": 0.0,
            "clarity": 0.0,
            "confidence": 0.0,
            "feedback": "No answer was provided. Please attempt to answer the question."
        }
    
    user_msg = f"""Interview Mode: {mode.upper()}
Difficulty: {difficulty}
Question: {question}
Candidate's Answer: {answer}

Evaluate this answer."""
    
    raw = await call_grok(EVALUATION_SYSTEM, user_msg, max_tokens=400)
    
    # Parse JSON - strip markdown fences if present
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip().rstrip("```").strip()
    
    try:
        data = json.loads(raw)
        return {
            "score": float(data.get("score", 5.0)),
            "correctness": float(data.get("correctness", 5.0)),
            "clarity": float(data.get("clarity", 5.0)),
            "confidence": float(data.get("confidence", 5.0)),
            "feedback": str(data.get("feedback", "Good attempt."))
        }
    except (json.JSONDecodeError, ValueError, KeyError):
        # Fallback: parse manually
        score = 5.0
        feedback = raw[:300] if len(raw) > 300 else raw
        return {
            "score": score,
            "correctness": score,
            "clarity": score,
            "confidence": score,
            "feedback": feedback or "Answer evaluated. Keep practicing."
        }
