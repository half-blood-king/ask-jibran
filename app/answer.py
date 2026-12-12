"""Extractive answers with citations, and abstention when evidence is weak."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from .expand import glossary_words
from .retrieval import Hit

ABSTAIN_TEXT = (
    "I don't have that in my sources. Try asking about experience, projects, "
    "skills, education or availability."
)

_WORD = re.compile(r"[a-z0-9+#.]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def tokens(text: str) -> set[str]:
    out: set[str] = set()
    for w in _WORD.findall(text.lower()):
        w = w.strip(".")
        out.add(w)
        if "." in w:  # "gerfin.net" also counts as "gerfin" and "net"; "node.js" stays whole too
            out.update(part for part in w.split(".") if len(part) > 2)
    return out - ENGLISH_STOP_WORDS - {""}


# Words that carry no topical signal for coverage (the subject is always Jibran).
GENERIC = {
    "jibran", "ali", "tell", "know", "used", "use", "work", "worked", "experience", "best", "good", "like",
    "did", "does", "done", "many", "much", "tool", "tools", "thing", "things", "kind", "build", "built",
    "own", "owned", "great", "recommend", "using", "get", "make", "made", "help", "helped", "role", "roles",
}


def _stem(word: str) -> str:
    return word[:5]


def coverage(question: str, hits: list[Hit]) -> tuple[float, int]:
    """Share of the question's topical words that appear in the retrieved evidence."""
    bridged = glossary_words(question)  # words the glossary can map to corpus vocabulary
    q = {w for w in tokens(question) if w not in GENERIC and w not in bridged}
    if not q:
        return 1.0, 0
    evidence: set[str] = set()
    for h in hits:
        evidence |= tokens(h.chunk.text) | tokens(h.chunk.heading)
    stems = {_stem(w) for w in evidence}
    matched = sum(1 for w in q if _stem(w) in stems)
    return matched / len(q), len(q)


@dataclass
class Answer:
    text: str
    abstained: bool
    citations: list[dict] = field(default_factory=list)


def build_answer(
    question: str,
    hits: list[Hit],
    min_score: float = 0.08,
    max_sentences: int = 3,
    original_question: str | None = None,
    min_coverage: float = 0.4,
) -> Answer:
    if not hits or hits[0].score < min_score:
        return Answer(ABSTAIN_TEXT, True)
    ratio, n = coverage(original_question or question, hits)
    if n >= 2 and ratio < min_coverage:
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
