"""Vercel entrypoint: exposes the Starlette app as an ASGI app at the root."""
from app.server import create_app

app = create_app()
