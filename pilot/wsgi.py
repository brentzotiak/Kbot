"""WSGI entry point for the isolated KBOT pilot application."""

from pilot.kbot_pilot import create_app

app = create_app()
