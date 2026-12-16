import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
    IS_PRODUCTION = APP_ENV == "production"

    SECRET_KEY = os.getenv("SECRET_KEY")

    if not IS_PRODUCTION and not SECRET_KEY:
        SECRET_KEY = "dev-only-change-this-before-deployment"

    if IS_PRODUCTION and not SECRET_KEY:
        raise RuntimeError("SECRET_KEY must be set in production.")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'instance' / 'stockpilot.db'}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_TIME_LIMIT = 3600

    DEBUG = (
        False if IS_PRODUCTION
        else os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    )

    SESSION_COOKIE_SECURE = IS_PRODUCTION
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"