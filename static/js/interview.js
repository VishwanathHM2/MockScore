// Interview Session Controller

let sessionId = null;
let currentQuestionId = null;
let currentQuestion = '';
let questionCount = 1;
let MAX_QUESTIONS = 8;
let pressureMode = false;
let currentDifficulty = 'medium';
let timerInterval = null;
let timeLimit = null;
let timeElapsed = 0;
let startTime = null;
let interviewComplete = false;

const MODE_LABELS = { hr: 'HR', technical: 'Technical', system_design: 'System Design' };

function init() {
    const raw = sessionStorage.getItem('interviewData');
    if (!raw) {
        window.location.href = '/';
        return;
    }

    const data = JSON.parse(raw);
    sessionId = data.session_id;
    currentQuestionId = data.question_id;
    currentQuestion = data.first_question;
    timeLimit = data.time_limit;

    pressureMode = sessionStorage.getItem('pressureMode') === 'true';
    const mode = sessionStorage.getItem('interviewMode') || 'hr';
    currentDifficulty = 'medium';

    // Set UI labels
    document.getElementById('modeBadge').textContent = MODE_LABELS[mode] || mode.toUpperCase();
    if (pressureMode) {
        document.getElementById('pressureBadge').style.display = 'inline-block';
    }
    updateDiffBadge(currentDifficulty);
    updateQuestionCounter();

    // Show first question
    showQuestion(currentQuestion, currentDifficulty);

    // Start timer if pressure mode
    if (pressureMode && timeLimit) {
        startTimer(timeLimit);
    }

    // Clear session storage
    sessionStorage.removeItem('interviewData');
}

function showQuestion(text, difficulty) {
    document.getElementById('questionText').textContent = text;
    document.getElementById('diffChip').textContent = capitalize(difficulty);

    // Reset answer state
    document.getElementById('answerInput').value = '';
    document.getElementById('answerInput').removeAttribute('data-base');
    updateWordCount();
    document.getElementById('submitBtn').disabled = false;
    document.getElementById('submitBtn').textContent = 'SUBMIT ANSWER';

    // Hide feedback, show answer panel
    document.getElementById('feedbackPanel').style.display = 'none';
    document.getElementById('answerPanel').style.display = 'flex';

    // Record start time
    startTime = Date.now();
}

function startTimer(seconds) {
    clearTimer();
    timeElapsed = 0;
    timeLimit = seconds;

    const container = document.getElementById('timerContainer');
    const fill = document.getElementById('timerFill');
    const text = document.getElementById('timerText');

    container.style.display = 'flex';
    fill.style.width = '100%';
    fill.className = 'timer-fill';
    text.textContent = seconds + 's';

    timerInterval = setInterval(() => {
        timeElapsed++;
        const remaining = timeLimit - timeElapsed;
        const pct = (remaining / timeLimit) * 100;

        fill.style.width = Math.max(0, pct) + '%';
        text.textContent = Math.max(0, remaining) + 's';

        if (pct <= 20) {
            fill.className = 'timer-fill danger';
        } else if (pct <= 40) {
            fill.className = 'timer-fill warning';
        }

        if (remaining <= 0) {
            clearTimer();
            // Auto-submit with current answer
            autoSubmit();
        }
    }, 1000);
}

function clearTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

async function autoSubmit() {
    const answer = document.getElementById('answerInput').value.trim();
    if (!answer) {
        document.getElementById('answerInput').value = '[No answer provided - time ran out]';
    }
    await submitAnswer(true);
}

async function submitAnswer(isAutoSubmit = false) {
    if (interviewComplete) return;

    const answer = document.getElementById('answerInput').value.trim();
    if (!answer && !isAutoSubmit) {
        alert('Please provide an answer before submitting.');
        return;
    }

    clearTimer();
    if (isRecording) stopRecording();

    const btn = document.getElementById('submitBtn');
    btn.disabled = true;
    btn.textContent = 'EVALUATING...';

    const timeTaken = startTime ? Math.floor((Date.now() - startTime) / 1000) : 0;

    try {
        const res = await fetch('/api/interview/answer', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId,
                question_id: currentQuestionId,
                answer_text: answer || '[No answer provided]',
                time_taken: timeTaken
            })
        });

        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Submission failed');
        }

        const data = await res.json();
        showFeedback(data);

        if (data.interview_complete) {
            interviewComplete = true;
        }

    } catch (err) {
        alert('Error: ' + err.message);
        btn.disabled = false;
        btn.textContent = 'SUBMIT ANSWER';
        if (pressureMode && timeLimit) startTimer(timeLimit);
    }
}

function showFeedback(data) {
    const ev = data.evaluation;

    // Show scores
    document.getElementById('scoreVal').textContent = ev.score.toFixed(1);
    document.getElementById('correctnessVal').textContent = ev.correctness.toFixed(1);
    document.getElementById('clarityVal').textContent = ev.clarity.toFixed(1);
    document.getElementById('confidenceVal').textContent = ev.confidence.toFixed(1);

    // Color scores
    colorScore('scoreVal', ev.score);
    colorScore('correctnessVal', ev.correctness);
    colorScore('clarityVal', ev.clarity);
    colorScore('confidenceVal', ev.confidence);

    // Filler words
    const fillerEl = document.getElementById('fillerInfo');
    if (ev.filler_word_count > 0) {
        fillerEl.textContent = `⚠️ ${ev.filler_word_count} filler word(s): ${ev.filler_words.join(', ')}`;
    } else {
        fillerEl.textContent = '✅ No filler words detected';
        fillerEl.style.color = 'var(--good)';
    }

    // AI Feedback
    document.getElementById('aiFeedback').textContent = ev.ai_feedback || '';

    // Difficulty change notice
    const diffNotice = document.getElementById('diffChangeNotice');
    if (data.new_difficulty) {
        currentDifficulty = data.new_difficulty;
        const dir = ['easy', 'medium', 'hard'].indexOf(data.new_difficulty) >
                    ['easy', 'medium', 'hard'].indexOf(currentDifficulty) ? '⬆️ Increased' : '⬇️ Decreased';
        diffNotice.textContent = `Difficulty ${dir} to ${capitalize(data.new_difficulty)}`;
        diffNotice.style.display = 'block';
        updateDiffBadge(data.new_difficulty);
    } else {
        diffNotice.style.display = 'none';
    }

    // Store next question data
    if (!data.interview_complete && data.next_question) {
        window._nextQuestion = {
            text: data.next_question,
            id: data.next_question_id,
            isInterruption: data.is_interruption,
            difficulty: data.new_difficulty || currentDifficulty,
            timeLimit: data.time_limit
        };
    } else {
        window._nextQuestion = null;
    }

    // Show interruption banner if needed
    if (data.is_interruption) {
        const banner = document.getElementById('interruptionBanner');
        banner.style.display = 'block';
        setTimeout(() => { banner.style.display = 'none'; }, 4000);
    }

    // Handle complete
    const nextBtn = document.getElementById('nextBtn');
    if (data.interview_complete) {
        nextBtn.textContent = 'VIEW RESULTS →';
        nextBtn.onclick = viewResults;
    } else {
        nextBtn.textContent = data.is_interruption ? '⚡ ANSWER FOLLOW-UP →' : 'NEXT QUESTION →';
        nextBtn.onclick = loadNextQuestion;
    }

    // Show feedback, hide answer
    document.getElementById('feedbackPanel').style.display = 'block';
    document.getElementById('answerPanel').style.display = 'none';
}

function loadNextQuestion() {
    if (!window._nextQuestion) {
        viewResults();
        return;
    }

    const next = window._nextQuestion;
    currentQuestionId = next.id;
    currentQuestion = next.text;
    questionCount++;

    updateQuestionCounter();
    showQuestion(next.text, next.difficulty);

    if (pressureMode && next.timeLimit) {
        startTimer(next.timeLimit);
    }

    window._nextQuestion = null;
}

async function viewResults() {
    // Trigger server-side finalization if not already done
    try {
        await fetch(`/api/interview/end/${sessionId}`, { method: 'POST' });
    } catch (e) {}
    window.location.href = `/result/${sessionId}`;
}

function updateQuestionCounter() {
    document.getElementById('questionCounter').textContent = `Q ${questionCount} / ${MAX_QUESTIONS}`;
}

function updateDiffBadge(diff) {
    document.getElementById('diffBadge').textContent = (diff || 'medium').toUpperCase();
}

function colorScore(elemId, score) {
    const el = document.getElementById(elemId);
    el.className = 'score-value ' + (score >= 7 ? 'good' : score >= 5 ? 'ok' : 'low');
}

function capitalize(str) {
    if (!str) return '';
    return str.charAt(0).toUpperCase() + str.slice(1);
}

// Initialize on load
document.addEventListener('DOMContentLoaded', init);
