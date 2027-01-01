"""Gunicorn entry point used by the pilot systemd service."""

from pilot.wsgi import app

__all__ = ["app"]
