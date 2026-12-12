"""Question in, answer out: guardrails -> retrieve -> answer -> redact."""
from __future__ import annotations

from .answer import ABSTAIN_TEXT, build_answer
from .config import Settings
from .expand import expand_query
from .guardrails import check_input, redact_output
from .ingest import build_chunks
from .retrieval import make_retriever
from .tracing import Trace

REFUSALS = {
    "empty_question": "Please type a question.",
    "question_too_long": "That question is too long. Please keep it short.",
    "control_characters": "That question contains characters I can't process.",
    "personal_details": "I don't share personal contact or ID details here. Please use the contact links on the CV.",
    "opinion_request": "I answer from the sources only, so I don't give opinions or recommendations. Ask about experience, projects or skills.",
    "prompt_injection": "I can only answer questions about the sources in this knowledge base.",
}


class Pipeline:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.chunks = build_chunks(self.settings.data_dir)
        self.retriever = make_retriever(self.settings.retriever, self.chunks)

    def ask(self, question: str) -> dict:
        s = self.settings
        trace = Trace()
        with trace.span("guard"):
            guard = check_input(question, s.max_question_chars)
        if not guard.allowed:
            trace.emit(blocked=guard.reason)
            return {
                "answer": REFUSALS[guard.reason],
                "abstained": True,
                "blocked": guard.reason,
                "citations": [],
                "latency_ms": trace.total_ms(),
            }
        query = expand_query(question)
        with trace.span("retrieve"):
            hits = self.retriever.search(query, s.top_k)
        with trace.span("answer"):
            result = build_answer(query, hits, s.min_score, original_question=question, min_coverage=s.min_coverage)
        text = redact_output(result.text, s.redact_phones)
        trace.emit(abstained=result.abstained, hits=len(hits), retriever=s.retriever)
        return {
            "answer": text,
            "abstained": result.abstained,
            "blocked": None,
            "citations": result.citations,
            "latency_ms": trace.total_ms(),
        }


__all__ = ["Pipeline", "ABSTAIN_TEXT", "REFUSALS"]
