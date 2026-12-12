"""Vercel entrypoint: exposes the Starlette app as an ASGI app."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.server import create_app  # noqa: E402

app = create_app()
