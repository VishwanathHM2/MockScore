import re
from typing import List, Tuple

FILLER_WORDS = [
    "um", "uh", "umm", "uhh", "like", "you know", "sort of", "kind of",
    "basically", "literally", "actually", "honestly", "right", "okay so",
    "so yeah", "i mean", "well", "anyway", "stuff", "things", "whatever",
    "i guess", "i think maybe", "probably maybe", "and stuff", "or something",
    "mmm", "hmm", "er", "err", "erm", "ah", "ahh"
]

def detect_filler_words(text: str) -> Tuple[int, List[str]]:
    if not text:
        return 0, []
    
    text_lower = text.lower()
    found = []
    
    for filler in FILLER_WORDS:
        pattern = r'\b' + re.escape(filler) + r'\b'
        matches = re.findall(pattern, text_lower)
        found.extend(matches)
    
    return len(found), list(set(found))


def calculate_confidence_from_text(text: str, filler_count: int) -> float:
    if not text:
        return 0.0
    
    word_count = len(text.split())
    if word_count == 0:
        return 0.0
    
    filler_ratio = filler_count / word_count
    base_confidence = 10.0
    
    # Penalize filler words
    confidence = base_confidence - (filler_ratio * 50)
    
    # Penalize very short answers
    if word_count < 10:
        confidence -= 3
    elif word_count < 20:
        confidence -= 1
    
    # Reward structured answers (longer, detailed)
    if word_count > 50:
        confidence += 1
    if word_count > 100:
        confidence += 0.5
    
    # Check for hedging language
    hedges = ["i'm not sure", "i don't know", "maybe", "possibly", "not really sure"]
    text_lower = text.lower()
    hedge_count = sum(1 for h in hedges if h in text_lower)
    confidence -= hedge_count * 0.5
    
    return max(0.0, min(10.0, round(confidence, 1)))


def calculate_clarity_from_text(text: str) -> float:
    if not text:
        return 0.0
    
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if not sentences:
        return 0.0
    
    word_count = len(text.split())
    avg_sentence_length = word_count / max(len(sentences), 1)
    
    clarity = 7.0
    
    # Ideal sentence length: 10-20 words
    if 10 <= avg_sentence_length <= 20:
        clarity += 1.5
    elif avg_sentence_length > 35:
        clarity -= 2  # Too long, hard to follow
    elif avg_sentence_length < 5:
        clarity -= 1  # Too choppy
    
    # Check for structure indicators
    structure_words = ["first", "second", "third", "finally", "additionally",
                       "moreover", "however", "therefore", "for example", "such as"]
    text_lower = text.lower()
    structure_count = sum(1 for w in structure_words if w in text_lower)
    clarity += min(structure_count * 0.3, 1.5)
    
    return max(0.0, min(10.0, round(clarity, 1)))
