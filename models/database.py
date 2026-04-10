import aiosqlite
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "interview.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS interviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL UNIQUE,
    mode TEXT NOT NULL,
    pressure_mode INTEGER DEFAULT 0,
    difficulty TEXT DEFAULT 'medium',
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    total_score REAL DEFAULT 0,
    question_count INTEGER DEFAULT 0,
    status TEXT DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    question_text TEXT NOT NULL,
    question_type TEXT DEFAULT 'main',
    asked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    difficulty TEXT DEFAULT 'medium',
    order_num INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    question_id INTEGER NOT NULL,
    answer_text TEXT,
    score REAL DEFAULT 0,
    correctness REAL DEFAULT 0,
    clarity REAL DEFAULT 0,
    confidence REAL DEFAULT 0,
    filler_word_count INTEGER DEFAULT 0,
    filler_words TEXT,
    ai_feedback TEXT,
    time_taken INTEGER DEFAULT 0,
    answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()

async def get_db():
    return aiosqlite.connect(DB_PATH)
