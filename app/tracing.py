"""Tiny stage-timing tracer. Emits one JSON log line per request."""
from __future__ import annotations

import json
import logging
import time
from contextlib import contextmanager

logger = logging.getLogger("ask_jibran")


class Trace:
    def __init__(self) -> None:
        self.spans: dict[str, float] = {}
        self._start = time.perf_counter()

    @contextmanager
    def span(self, name: str):
        t0 = time.perf_counter()
        try:
            yield
        finally:
            self.spans[name] = round((time.perf_counter() - t0) * 1000, 3)

    def total_ms(self) -> float:
        return round((time.perf_counter() - self._start) * 1000, 3)

    def emit(self, **fields) -> None:
        logger.info(json.dumps({**fields, "spans_ms": self.spans, "total_ms": self.total_ms()}))
