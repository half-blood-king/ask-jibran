"""Extractive answers with citations, and abstention when evidence is weak."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from .retrieval import Hit

ABSTAIN_TEXT = (
    "I don't have that in my sources. Try asking about experience, projects, "
    "skills, education or availability."
)

_WORD = re.compile(r"[a-z0-9+#.]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def tokens(text: str) -> set[str]:
    return {w.strip(".") for w in _WORD.findall(text.lower())} - ENGLISH_STOP_WORDS - {""}


@dataclass
class Answer:
    text: str
    abstained: bool
    citations: list[dict] = field(default_factory=list)


def build_answer(question: str, hits: list[Hit], min_score: float = 0.08, max_sentences: int = 3) -> Answer:
    if not hits or hits[0].score < min_score:
        return Answer(ABSTAIN_TEXT, True)

    q_tokens = tokens(question)
    scored: list[tuple[float, int, int, str]] = []
    for rank, hit in enumerate(hits):
        for pos, sentence in enumerate(_SENTENCE.split(hit.chunk.text)):
            overlap = len(q_tokens & (tokens(sentence) | tokens(hit.chunk.heading)))
            if overlap:
                scored.append((overlap + hit.score, rank, pos, sentence.strip()))
    if not scored:
        return Answer(ABSTAIN_TEXT, True)

    best = sorted(scored, key=lambda t: -t[0])[:max_sentences]
    best.sort(key=lambda t: (t[1], t[2]))  # keep source order so the answer reads naturally
    used_ranks = {t[1] for t in best}
    citations = [
        {"id": h.chunk.id, "source": h.chunk.source, "heading": h.chunk.heading, "score": round(h.score, 3)}
        for rank, h in enumerate(hits)
        if rank in used_ranks
    ]
    return Answer(" ".join(t[3] for t in best), False, citations)
