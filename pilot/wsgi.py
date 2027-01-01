"""WSGI entry point for the isolated KBOT pilot application."""

import os

from pilot.kbot_pilot import create_app

# nginx already removed the public prefix. Gunicorn would reject the internal
# path before calling Flask if it also tried to strip SCRIPT_NAME. Consume the
# setting once at worker startup, then set it in WSGI only for URL generation.
prefix = os.environ.pop("SCRIPT_NAME", "").rstrip("/")
app = create_app({"APPLICATION_ROOT": prefix or "/"})

if prefix:
    flask_wsgi = app.wsgi_app

    def mounted(environ, start_response):
        environ["SCRIPT_NAME"] = prefix
        return flask_wsgi(environ, start_response)

    app.wsgi_app = mounted
