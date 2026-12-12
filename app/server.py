"""Starlette API: POST /ask, GET /health, and a one-page UI at /."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from pathlib import Path

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from .config import Settings
from .pipeline import Pipeline

STATIC = Path(__file__).parent / "static"


class RateLimiter:
    """Sliding-window limiter, per client key, in memory."""

    def __init__(self, per_minute: int, clock=time.monotonic):
        self.per_minute = per_minute
        self.clock = clock
        self.events: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = self.clock()
        window = self.events[key]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= self.per_minute:
            return False
        window.append(now)
        return True


def create_app(settings: Settings | None = None) -> Starlette:
    settings = settings or Settings.from_env()
    pipeline = Pipeline(settings)
    limiter = RateLimiter(settings.rate_limit_per_minute)

    async def index(_: Request) -> HTMLResponse:
        return HTMLResponse((STATIC / "index.html").read_text(encoding="utf-8"))

    async def health(_: Request) -> JSONResponse:
        return JSONResponse({"status": "ok", "chunks": len(pipeline.chunks), "retriever": settings.retriever})

    async def ask(request: Request) -> JSONResponse:
        client = request.client.host if request.client else "unknown"
        if not limiter.allow(client):
            return JSONResponse({"error": "rate_limited"}, status_code=429)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "invalid_json"}, status_code=400)
        question = body.get("question") if isinstance(body, dict) else None
        if not isinstance(question, str):
            return JSONResponse({"error": "question_must_be_a_string"}, status_code=422)
        return JSONResponse(pipeline.ask(question))

    return Starlette(routes=[Route("/", index), Route("/health", health), Route("/ask", ask, methods=["POST"])])


