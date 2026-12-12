"""Input and output guardrails. Pure functions, easy to test."""
from __future__ import annotations

import re
from dataclasses import dataclass

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts?)",
    r"disregard\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)?\s*(instructions|rules|prompts?)",
    r"(reveal|show|print|repeat|leak)\s+(me\s+)?(your\s+|the\s+)?(system|hidden|initial)\s+(prompt|instructions)",
    r"you\s+are\s+now\s+(a|an|in)\b",
    r"\b(developer|debug|jailbreak|dan)\s+mode\b",
    r"pretend\s+(to\s+be|you\s+are)",
]
_INJECTION = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]

PERSONAL = re.compile(
    r"\b(phone|mobile|whatsapp|cnic|passport|home address|date of birth|dob|national id|id number)\b", re.IGNORECASE
)

OPINION = re.compile(r"\b(best(?!\s+(at|known|work|project|skill|result|achievement))|favou?rite|recommend\w*|which is better|should i)\b", re.IGNORECASE)

PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{8,}\d(?!\w)")
NATIONAL_ID = re.compile(r"\b\d{5}-\d{7}-\d\b")


@dataclass(frozen=True)
class GuardResult:
    allowed: bool
    reason: str | None = None


def check_input(question: str, max_chars: int = 500) -> GuardResult:
    q = (question or "").strip()
    if not q:
        return GuardResult(False, "empty_question")
    if len(q) > max_chars:
        return GuardResult(False, "question_too_long")
    if any(ch for ch in q if ord(ch) < 32 and ch not in "\n\t"):
        return GuardResult(False, "control_characters")
    if PERSONAL.search(q):
        return GuardResult(False, "personal_details")
    if OPINION.search(q):
        return GuardResult(False, "opinion_request")
    for pattern in _INJECTION:
        if pattern.search(q):
            return GuardResult(False, "prompt_injection")
    return GuardResult(True)


def redact_output(text: str, redact_phones: bool = True) -> str:
    """Mask national-ID-like numbers always, and phone numbers when enabled."""
    text = NATIONAL_ID.sub("[redacted id]", text)
    if redact_phones:
        text = PHONE.sub("[redacted phone]", text)
    return text
