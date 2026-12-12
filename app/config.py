from __future__ import annotations

import os
from dataclasses import dataclass


def _bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    data_dir: str = "data"
    top_k: int = 4
    min_score: float = 0.08
    min_coverage: float = 0.4
    max_question_chars: int = 500
    redact_phones: bool = True
    rate_limit_per_minute: int = 30
    use_llm: bool = True  # only takes effect when GEMINI_API_KEY is set
    retriever: str = "hybrid"  # "tfidf", "lsa" or "hybrid"

    @classmethod
    def from_env(cls) -> "Settings":
        e = os.environ
        return cls(
            data_dir=e.get("DATA_DIR", cls.data_dir),
            top_k=int(e.get("TOP_K", cls.top_k)),
            min_score=float(e.get("MIN_SCORE", cls.min_score)),
            min_coverage=float(e.get("MIN_COVERAGE", cls.min_coverage)),
            max_question_chars=int(e.get("MAX_QUESTION_CHARS", cls.max_question_chars)),
            redact_phones=_bool(e.get("REDACT_PHONES"), cls.redact_phones),
            rate_limit_per_minute=int(e.get("RATE_LIMIT_PER_MINUTE", cls.rate_limit_per_minute)),
            use_llm=_bool(e.get("USE_LLM"), cls.use_llm),
            retriever=e.get("RETRIEVER", cls.retriever),
        )
