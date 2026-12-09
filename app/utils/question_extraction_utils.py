# app/utils/question_extraction_utils.py
"""
"AI agent" half of the bulk-question-upload pipeline. Takes plain text
(from utils/file_reader_utils.py) and figures out what questions are in
it, returning dicts shaped exactly like QuestionCreateRequest expects:
{"text", "type", "difficulty", "options": [{"id","label"},...], "correct_option", "answer"}

Two MCQ input shapes are handled:
1. "Answer-key" style — question followed by ONLY the correct answer
   (e.g. "Answer: C) head()"), no other options listed. Parsed
   deterministically via regex (so the correct answer is never
   hallucinated), then one batched LLM call invents the 3 wrong-answer
   distractors for every question at once.
2. "Full options" style — the file already lists all answer choices.
   Extracted directly via an LLM prompt.

This mirrors the same design used in the standalone mock-interview agent
(mock_interview_ai_agent/utils/question_ai.py) but returns data shaped
for this app's QuestionCreateRequest/Question model instead.
"""

import json
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"

MAX_INPUT_CHARS = 12000
OPTION_LETTERS = ["a", "b", "c", "d"]

_Q_LINE_RE = re.compile(r'^\s*(?:Q\.?\s*)?(\d{1,3})[\.\)]\s*(.+\S)\s*$')
_ANSWER_LINE_RE = re.compile(
    r'^\s*(?:Answer|Ans)\s*[:\-]\s*(?:([A-Da-d])\s*[\.\)]\s*)?(.+\S)\s*$',
    re.IGNORECASE,
)
# Matches a single MCQ option line, e.g. "A. x", "B) 2x"
_OPTION_LINE_RE = re.compile(r'^\s*([A-Da-d])[\.\)]\s*(.+\S)\s*$')
# Matches "Correct Answer: B", "Answer: B", "Ans - B" where the file already
# lists full options and this line just names which letter is right — no
# answer text needed here, unlike _ANSWER_LINE_RE above.
_CORRECT_LETTER_LINE_RE = re.compile(
    r'^\s*(?:Correct\s+)?(?:Answer|Ans)\s*[:\-]\s*([A-Da-d])\b',
    re.IGNORECASE,
)


def _normalize_glued_pdf_lines(text: str) -> str:
    """
    Some PDF extractors drop the line break right after a short
    answer-key line, gluing it onto whatever comes next — e.g.
    "Correct Answer: C7. Which measure..." or "D. -1Correct Answer: B"
    instead of each being its own line. Split those specific joins back
    apart before parsing, so the line-based parser below can see each
    question/answer on its own line.
    """
    text = re.sub(r'([A-Da-d])(?=\d{1,3}[\.\)]\s)', r'\1\n', text)
    text = re.sub(r'(?<=\S)((?:Correct\s+)?(?:Answer|Ans)\s*[:\-])', r'\n\1', text)
    return text


def _call_groq(prompt: str, temperature: float = 0.2) -> str:
    if not GROQ_API_KEY:
        return ""
    try:
        res = requests.post(
            GROQ_URL,
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature,
            },
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            timeout=30,
        )
        if res.status_code == 200:
            return res.json()["choices"][0]["message"]["content"].strip()
        return ""
    except Exception:
        return ""


def _clean_json_block(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    return cleaned


def _fallback_line_split(text: str, q_type: str) -> list:
    """Last resort if the LLM is unavailable — keeps the import working
    in a degraded way instead of returning nothing.

    Files are commonly a title line (e.g. "Spring Boot Microservices -
    10 Two-Mark Questions") followed by explicitly numbered questions
    ("1. What is...?"). If the file has numbered lines like that, treat
    ONLY those numbered lines as questions and ignore everything else —
    otherwise the title/header lines get counted as extra "questions"
    (e.g. a 10-question file coming out as 12). Only fall back to the
    old "every non-empty line" heuristic when the file has no numbering
    at all.
    """
    raw_lines = text.splitlines()
    numbered_lines = [ln for ln in raw_lines if _Q_LINE_RE.match(ln.strip())]
    source_lines = numbered_lines if len(numbered_lines) >= 2 else raw_lines

    questions = []
    for raw_line in source_lines:
        line = raw_line.strip().lstrip("-*• ").strip()
        line = re.sub(r"^(?:Q\.?\s*)?\d+[\.\)]\s*", "", line, flags=re.IGNORECASE)
        if not line or line.startswith("#") or len(line) < 8:
            continue
        if line.lower().startswith(("answer", "ans:", "ans-")):
            continue
        entry = {
            "text": line,
            "type": q_type,
            "difficulty": "Medium",
            "options": None,
            "correct_option": None,
        }
        if q_type == "MCQ":
            entry["options"] = [
                {"id": "a", "label": "(distractor options unavailable — AI extraction failed)"},
                {"id": "b", "label": "Option B"},
                {"id": "c", "label": "Option C"},
                {"id": "d", "label": "Option D"},
            ]
            entry["correct_option"] = "a"
        questions.append(entry)
    return questions


# ── MCQ full-options parsing (deterministic, no LLM needed) ─────────────

def _regex_parse_full_options(text: str) -> list:
    """
    Parses files where each question is already followed by its own real
    A–D options and then a line naming which one is correct, e.g.:
        1. What is the derivative of x²?
        A. x
        B. 2x
        C. x²
        D. 2
        Correct Answer: B
    Question text, every option's label, and the correct letter all come
    straight from the file — nothing invented, no LLM call needed, so it
    works even if the AI extraction call is unavailable.
    """
    text = _normalize_glued_pdf_lines(text)
    items = []
    pending_question = None
    pending_options = {}

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        correct_match = _CORRECT_LETTER_LINE_RE.match(line)
        if correct_match and pending_question and len(pending_options) >= 2:
            letter = correct_match.group(1).lower()
            if letter in pending_options:
                items.append({
                    "question": pending_question,
                    "options": dict(pending_options),
                    "correct_option": letter,
                })
            pending_question, pending_options = None, {}
            continue

        opt_match = _OPTION_LINE_RE.match(line)
        if opt_match and pending_question:
            letter = opt_match.group(1).lower()
            pending_options[letter] = opt_match.group(2).strip()
            continue

        q_match = _Q_LINE_RE.match(line)
        if q_match:
            pending_question = q_match.group(2).strip()
            pending_options = {}
            continue

    return items


def _build_mcq_from_full_options(items: list) -> list:
    questions = []
    for item in items:
        options = [
            {"id": letter, "label": item["options"][letter]}
            for letter in OPTION_LETTERS if letter in item["options"]
        ]
        questions.append({
            "text": item["question"],
            "type": "MCQ",
            "difficulty": "Medium",
            "options": options,
            "correct_option": item["correct_option"],
        })
    return questions


# ── MCQ answer-key parsing (deterministic) ───────────────────────────────

def _regex_parse_answer_key(text: str) -> list:
    items = []
    pending_question = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        ans_match = _ANSWER_LINE_RE.match(line)
        if ans_match and pending_question is not None:
            letter = ans_match.group(1)
            items.append({
                "question": pending_question,
                "correct_letter": letter.lower() if letter else None,
                "correct_text": ans_match.group(2).strip(),
            })
            pending_question = None
            continue
        q_match = _Q_LINE_RE.match(line)
        if q_match:
            pending_question = q_match.group(2).strip()
    return items


def _generate_distractors_batch(items: list) -> list:
    numbered = "\n".join(
        f'{i + 1}. Question: {it["question"]} | Correct answer: {it["correct_text"]}'
        for i, it in enumerate(items)
    )
    prompt = f"""
You are building a multiple-choice quiz. For each numbered item below you
are given a question and its correct answer. For EACH item, invent
exactly 3 other answer options that are plausible but WRONG — similar in
style/length to the correct answer, on the same topic, but incorrect.

Respond with ONLY a JSON array (no markdown fences, no commentary), with
one entry per numbered item IN THE SAME ORDER, each shaped exactly like:
{{"distractors": ["wrong option 1", "wrong option 2", "wrong option 3"]}}

ITEMS:
{numbered}
"""
    response = _call_groq(prompt, temperature=0.5)
    try:
        cleaned = _clean_json_block(response)
        parsed = json.loads(cleaned)
        if not isinstance(parsed, list):
            raise ValueError("expected list")
    except Exception:
        return [[] for _ in items]

    result = []
    for i in range(len(items)):
        try:
            distractors = parsed[i].get("distractors") or []
        except Exception:
            distractors = []
        result.append([str(d).strip() for d in distractors if str(d).strip()][:3])
    return result


def _assemble_mcq_options(correct_letter, correct_text, distractors):
    while len(distractors) < 3:
        distractors.append("None of the other options")

    slots = {}
    if correct_letter in OPTION_LETTERS:
        slots[correct_letter] = correct_text
        remaining_letters = [l for l in OPTION_LETTERS if l != correct_letter]
    else:
        slots["a"] = correct_text
        remaining_letters = OPTION_LETTERS[1:]

    for letter, distractor in zip(remaining_letters, distractors):
        slots[letter] = distractor

    correct_option = correct_letter if correct_letter in OPTION_LETTERS else "a"
    options = [{"id": letter, "label": slots[letter]} for letter in OPTION_LETTERS if letter in slots]
    return options, correct_option


def _build_mcq_from_answer_key(items: list) -> list:
    distractor_sets = _generate_distractors_batch(items)
    questions = []
    for item, distractors in zip(items, distractor_sets):
        options, correct_option = _assemble_mcq_options(
            item["correct_letter"], item["correct_text"], distractors
        )
        questions.append({
            "text": item["question"],
            "type": "MCQ",
            "difficulty": "Medium",
            "options": options,
            "correct_option": correct_option,
        })
    return questions


# ── Full-options / generic extraction (LLM-direct) ───────────────────────

# ── Coding/Voice: "N. Title / Question: ... / Answer: ..." documents ─────
# Many question PDFs are laid out as a numbered heading, a "Question:" line
# with the real problem statement, then an "Answer:" block (code or a model
# answer). Parse that shape directly instead of asking the LLM to "clean up"
# each question — the LLM tended to keep only the short heading ("Create a
# Pandas DataFrame") and drop the actual statement ("Write a Python program
# to create a DataFrame from a dictionary"), so students were asked a vague
# one-line title that didn't match the PDF.
_QA_BLOCK_RE = re.compile(
    r"^[ \t]*\d+[.)][ \t]*(?P<title>[^\n]+?)[ \t]*\n[ \t]*Question[ \t]*:[ \t]*(?P<q>.*?)[ \t\n]*Answer[ \t]*:[ \t]*(?P<a>.*?)"
    r"(?=^[ \t]*\d+[.)][ \t]*[^\n]+\n[ \t]*Question[ \t]*:|\Z)",
    re.MULTILINE | re.DOTALL | re.IGNORECASE,
)


def _regex_parse_qa_blocks(text: str, q_type: str) -> list:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    items = []
    for m in _QA_BLOCK_RE.finditer(text):
        title = m.group("title").strip()
        statement = re.sub(r"\s+", " ", m.group("q")).strip()
        answer = m.group("a").strip()
        if not statement:
            continue
        items.append({
            "text": f"{title}: {statement}" if title else statement,
            "type": q_type,
            "difficulty": "Medium",
            "options": None,
            "correct_option": None,
            "answer": answer or None,
        })
    return items


def _build_prompt(text: str, q_type: str) -> str:
    if q_type == "MCQ":
        return f"""
You are importing multiple-choice interview questions into a question
bank. Below is raw text extracted from an uploaded document, which
already lists each question's answer options in full.

Extract every real multiple-choice question you can find, together with
its answer options and which one is correct. If the correct answer isn't
marked, use your own subject knowledge to determine it — never leave it
blank.

Ignore document furniture that is not itself a question: headers, page
numbers, instructions, section titles.

Respond with ONLY a JSON array (no markdown fences, no commentary),
where each item has exactly this shape:
{{"question": "...", "difficulty": "Easy|Medium|Hard",
  "options": {{"a": "...", "b": "...", "c": "...", "d": "..."}}, "correct_option": "a"}}

DOCUMENT TEXT:
\"\"\"{text}\"\"\"
"""
    label = "open-ended verbal interview questions" if q_type == "Voice" else "coding/programming problems"
    answer_desc = (
        "a concise model answer (a few sentences)" if q_type == "Voice"
        else "a correct, complete reference solution (real code, not a description of one)"
    )
    return f"""
You are importing {label} into a question bank. Below is raw text
extracted from an uploaded document. Extract every real question/problem
you can find. Keep the FULL problem statement (e.g. the text after a
"Question:" label) as written — never shorten it to just a heading. If a
short heading/title precedes the statement, write it as "Title: statement".
Ignore document furniture that is not itself a question.

Each question in this document is very likely followed by its own
answer/solution (e.g. after a line starting "Answer:"). If a question has
one, extract it as well — {answer_desc}. If a question genuinely has no
answer/solution given in the document, use null for "answer" rather than
inventing one.

Respond with ONLY a JSON array (no markdown fences, no commentary),
where each item has exactly this shape:
{{"question": "...", "difficulty": "Easy|Medium|Hard", "answer": "..." or null}}

DOCUMENT TEXT:
\"\"\"{text}\"\"\"
"""


def _extract_via_full_prompt(text: str, q_type: str) -> list:
    truncated = text[:MAX_INPUT_CHARS]
    prompt = _build_prompt(truncated, q_type)
    response = _call_groq(prompt, temperature=0.2)

    try:
        cleaned = _clean_json_block(response)
        raw_items = json.loads(cleaned)
        if not isinstance(raw_items, list):
            raise ValueError("Expected a JSON array")
    except Exception:
        return _fallback_line_split(text, q_type)

    questions = []
    for item in raw_items:
        question_text = (item.get("question") or "").strip()
        if not question_text:
            continue

        entry = {
            "text": question_text,
            "type": q_type,
            "difficulty": item.get("difficulty") or "Medium",
            "options": None,
            "correct_option": None,
            # Only meaningful for Voice/Coding — MCQ correctness is carried
            # by correct_option instead, so leave this unset there.
            "answer": (str(item.get("answer")).strip() or None) if q_type != "MCQ" and item.get("answer") else None,
        }
        if q_type == "MCQ":
            options = item.get("options") or {}
            correct = str(item.get("correct_option", "")).strip().lower()
            if len(options) < 2 or correct not in options:
                continue
            entry["options"] = [{"id": k, "label": v} for k, v in options.items()]
            entry["correct_option"] = correct

        questions.append(entry)

    return questions or _fallback_line_split(text, q_type)


# ── Public entry point ────────────────────────────────────────────────

def extract_questions_from_text(text: str, q_type: str) -> list:
    """
    q_type: one of 'MCQ', 'Voice', 'Coding'
    Returns a list of dicts shaped for QuestionCreateRequest:
    {"text", "type", "difficulty", "options", "correct_option"}
    """
    if q_type not in {"MCQ", "Voice", "Coding"}:
        raise ValueError(f"Unknown question type '{q_type}'")

    if q_type == "MCQ":
        full_option_items = _regex_parse_full_options(text)
        if len(full_option_items) >= 3:
            return _build_mcq_from_full_options(full_option_items)

        answer_key_items = _regex_parse_answer_key(text)
        if len(answer_key_items) >= 3:
            return _build_mcq_from_answer_key(answer_key_items)
        return _extract_via_full_prompt(text, q_type)

    qa_items = _regex_parse_qa_blocks(text, q_type)
    if qa_items:
        return qa_items

    return _extract_via_full_prompt(text, q_type)