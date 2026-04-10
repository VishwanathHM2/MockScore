// Web Speech API integration
let recognition = null;
let isRecording = false;

function initSpeech() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        document.getElementById('micBtn').style.display = 'none';
        console.warn('Speech recognition not supported in this browser.');
        return false;
    }

    recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    recognition.onstart = () => {
        isRecording = true;
        const btn = document.getElementById('micBtn');
        btn.textContent = '🔴 Recording...';
        btn.classList.add('recording');
    };

    recognition.onresult = (event) => {
        let final = '';
        let interim = '';

        for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
                final += transcript + ' ';
            } else {
                interim += transcript;
            }
        }

        const textarea = document.getElementById('answerInput');
        const base = textarea.getAttribute('data-base') || '';
        textarea.value = base + final + interim;
        if (final) {
            textarea.setAttribute('data-base', base + final);
        }
        updateWordCount();
    };

    recognition.onerror = (event) => {
        console.error('Speech error:', event.error);
        stopRecording();
    };

    recognition.onend = () => {
        if (isRecording) {
            // Auto-restart if still in recording mode
            try { recognition.start(); } catch(e) { stopRecording(); }
        }
    };

    return true;
}

function toggleSpeech() {
    if (!recognition && !initSpeech()) {
        alert('Speech recognition is not supported in your browser. Please use Chrome or Edge.');
        return;
    }

    if (isRecording) {
        stopRecording();
    } else {
        startRecording();
    }
}

function startRecording() {
    const textarea = document.getElementById('answerInput');
    textarea.setAttribute('data-base', textarea.value || '');
    try {
        recognition.start();
    } catch(e) {
        console.error('Could not start recognition:', e);
    }
}

function stopRecording() {
    isRecording = false;
    const btn = document.getElementById('micBtn');
    btn.textContent = '🎤 Speak';
    btn.classList.remove('recording');
    if (recognition) {
        try { recognition.stop(); } catch(e) {}
    }
    // Clean up the base attribute
    const textarea = document.getElementById('answerInput');
    textarea.removeAttribute('data-base');
}

function clearAnswer() {
    if (isRecording) stopRecording();
    const textarea = document.getElementById('answerInput');
    textarea.value = '';
    textarea.removeAttribute('data-base');
    updateWordCount();
}

function updateWordCount() {
    const text = document.getElementById('answerInput').value.trim();
    const count = text ? text.split(/\s+/).length : 0;
    document.getElementById('wordCount').textContent = count + ' word' + (count !== 1 ? 's' : '');
}

document.addEventListener('DOMContentLoaded', () => {
    const ta = document.getElementById('answerInput');
    if (ta) {
        ta.addEventListener('input', updateWordCount);
        initSpeech();
    }
});
