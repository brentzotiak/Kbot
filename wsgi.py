"""Gunicorn entry point used by the pilot systemd service."""

from pilot.kbot_pilot import create_app

app = create_app()
