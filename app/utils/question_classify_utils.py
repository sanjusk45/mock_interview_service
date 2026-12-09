# app/utils/question_classify_utils.py
#
# LLM-assisted question classification ("API agent"). This is a fallback
# for ambiguous rows during bulk import — e.g. a .txt file where extension
# alone can't tell whether a line is a plain interview question (Voice) or
# a coding prompt (Coding) or has real MCQ structure. Deterministic checks
# (file extension, presence of option columns) should always be tried
# first in the caller; this is only invoked when those are inconclusive.
import os
import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"

ALLOWED_TYPES = {"MCQ", "Voice", "Coding"}


def classify_question_type(question_text: str) -> str | None:
    """
    Ask the LLM agent whether a question belongs in the MCQ, Voice, or
    Coding round. Returns None (never raises) if the key isn't configured
    or the call fails — callers should fall back to a deterministic
    default (e.g. "Voice") rather than block the import on this.
    """
    if not GROQ_API_KEY or not question_text.strip():
        return None

    prompt = (
        "Classify the following interview question into exactly one category: "
        "MCQ (a multiple-choice question), Voice (a spoken/conceptual question "
        "with no code involved), or Coding (a programming problem the candidate "
        "must write code to solve). Reply with only one word: MCQ, Voice, or Coding.\n\n"
        f"Question: {question_text.strip()[:1000]}"
    )
    try:
        res = requests.post(
            GROQ_URL,
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": 5,
            },
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            timeout=10,
        )
        if res.status_code != 200:
            return None
        answer = res.json()["choices"][0]["message"]["content"].strip()
        for t in ALLOWED_TYPES:
            if t.lower() in answer.lower():
                return t
        return None
    except Exception:
        return None


def classify_batch(questions: list[str]) -> list[str | None]:
    """Classify a list of question texts. Best-effort, one call per question."""
    return [classify_question_type(q) for q in questions]