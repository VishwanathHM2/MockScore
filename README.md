# AI Interview Simulator

Full-stack AI-powered interview simulator with Pressure Mode, voice input, and performance analytics.

## Tech Stack
- **Backend**: FastAPI (Python)
- **Frontend**: HTML, CSS, JavaScript (no frameworks)
- **Database**: SQLite (auto-created on first run)
- **AI**: Grok API (xAI)
- **Speech**: Web Speech API (browser-native)

## Folder Structure
```
interview_simulator/
├── main.py                         # FastAPI app entry point
├── requirements.txt
├── .env                            # API key config
├── interview.db                    # Auto-created SQLite DB
├── models/
│   ├── database.py                 # DB init + schema
│   └── schemas.py                  # Pydantic models
├── routes/
│   ├── interview.py                # Interview API routes
│   └── dashboard.py                # Dashboard API route
├── services/
│   ├── ai_service.py               # Grok API calls
│   └── interview_service.py        # Core business logic
├── utils/
│   ├── filler_detector.py          # Python filler word detection
│   └── session_manager.py          # In-memory session state
├── static/
│   ├── css/main.css
│   └── js/
│       ├── interview.js            # Interview session controller
│       └── speech.js               # Web Speech API integration
└── templates/
    ├── index.html                  # Landing / config page
    ├── interview.html              # Interview session page
    ├── dashboard.html              # Performance dashboard
    └── result.html                 # Interview results page
```

## Setup & Run

### 1. Get a Grok API Key
Sign up at https://console.x.ai and create an API key.

### 2. Configure environment
Edit `.env`:
```
GROK_API_KEY=your_actual_key_here
```

### 3. Install dependencies
```bash
cd interview_simulator
pip install -r requirements.txt
```

### 4. Run the server
```bash
python main.py
```
Or:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Open in browser
```
http://localhost:8000
```

## Features

### Interview Modes
- **HR** – Behavioral questions, situational judgment
- **Technical** – DSA, algorithms, programming concepts
- **System Design** – Architecture and design questions

### Pressure Mode
- Per-question countdown timer (60–120s based on difficulty)
- 30% chance of interruption/follow-up questions after Q2
- Dynamic difficulty adjustment based on answer scores

### Voice Input
- Click "🎤 Speak" to activate browser microphone
- Real-time speech-to-text using Web Speech API
- Works in Chrome and Edge (best support)

### AI Evaluation (per answer)
- **Score** (0–10): Overall quality
- **Correctness** (0–10): Factual accuracy
- **Clarity** (0–10): Structure and communication
- **Confidence** (0–10): Tone and assertiveness
- **Filler word detection**: um, uh, like, basically, etc.
- **AI Feedback**: 2–3 sentences of specific advice

### Dashboard
- Total interviews, average score, best score
- Full history with clickable session details
- Per-question breakdown with all metrics

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/interview/start | Start a new interview session |
| POST | /api/interview/answer | Submit an answer |
| POST | /api/interview/end/{id} | End interview manually |
| GET | /api/interview/detail/{id} | Get full session details |
| GET | /api/dashboard/ | Get dashboard stats |

## Notes
- Each session has 8 questions max
- SQLite DB is auto-initialized on first startup
- Voice input requires HTTPS or localhost
- Sessions are kept in memory; DB stores history permanently
