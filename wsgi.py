"""WSGI entrypoint for production servers.

Usage:
  waitress-serve --listen=0.0.0.0:8000 wsgi:application
  gunicorn -w 4 -b 0.0.0.0:8000 wsgi:application
"""

from app import create_app

application = create_app()
