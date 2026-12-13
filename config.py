import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # A random per-process key is used when SECRET_KEY is not set, so a
    # missing env var never ships a guessable key. Set SECRET_KEY in
    # production to keep sessions valid across restarts.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    # SQLite database path (override with the DATABASE_PATH env var, e.g.
    # for tests or a different data directory).
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH",
        os.path.join(BASE_DIR, "instance", "air_quality.db"),
    )
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "dataset", "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    MODEL_DIR = os.path.join(BASE_DIR, "models", "saved_model")
    REPORT_DIR = os.path.join(BASE_DIR, "reports")
    ALLOWED_EXTENSIONS = {"csv"}

    # Session cookie hardening.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Set FLASK_SECURE_COOKIES=1 when serving over HTTPS.
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_SECURE_COOKIES") == "1"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
