import os
from typing import List
from pydantic import BaseModel

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


DEFAULT_DEV_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


def _load_cors_origins() -> List[str]:
    raw = os.getenv("CORS_ORIGINS", "")
    origins = [o.strip() for o in raw.split(",") if o.strip()] if raw else list(DEFAULT_DEV_ORIGINS)
    frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
    if frontend_url and frontend_url not in origins:
        origins.append(frontend_url)
    return origins


def _load_jwt_secret() -> str:
    env = os.getenv("APP_ENV", "development").lower()
    secret = os.getenv("JWT_SECRET_KEY", "").strip()
    if env == "production" and (not secret or secret == "change-me-in-production"):
        raise RuntimeError("JWT_SECRET_KEY must be set to a strong value in production.")
    return secret or "mediroute-local-dev-secret"


class Settings(BaseModel):
    APP_NAME: str = "MediRoute Integration Gateway"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

    SECRET_KEY: str = _load_jwt_secret()
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 24)))

    DB_HOST: str = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT: int = int(os.getenv("DB_PORT", "3306"))
    DB_USER: str = os.getenv("DB_USER", "root")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_NAME: str = os.getenv("DB_NAME", "mediroute_db")
    DB_SSL: bool = os.getenv("DB_SSL", "false").lower() in ("1", "true", "yes", "required")

    CORS_ORIGINS: List[str] = _load_cors_origins()


settings = Settings()
