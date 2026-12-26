"""Load settings from the project-root .env (parent of backend/)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    if raw is None:
        return default
    return int(raw)


def _env_float(name: str, default: float) -> float:
    raw = _env(name)
    if raw is None:
        return default
    return float(raw)


class Settings:
    """Connection and plant-threshold settings. Passwords come from .env only."""

    PROJECT_ROOT: Path = PROJECT_ROOT
    BACKEND_DIR: Path = BACKEND_DIR

    LOCAL_DB_HOST: str = _env("LOCAL_DB_HOST", "localhost") or "localhost"
    LOCAL_DB_PORT: int = _env_int("LOCAL_DB_PORT", 3306)
    LOCAL_DB_USER: str = _env("LOCAL_DB_USER", "iot") or "iot"
    LOCAL_DB_PASSWORD: str = _env("LOCAL_DB_PASSWORD", "Iot#2026") or "Iot#2026"
    LOCAL_DB_NAME: str = _env("LOCAL_DB_NAME", "iot_db") or "iot_db"

    RDS_HOST: str = _env("RDS_HOST", "") or ""
    RDS_PORT: int = _env_int("RDS_PORT", 3306)
    RDS_USER: str = _env("RDS_USER", "") or ""
    RDS_PASSWORD: str = _env("RDS_PASSWORD", "") or ""
    RDS_NAME: str = _env("RDS_NAME", "iot_db") or "iot_db"

    CAMERA_INDEX: int = _env_int("CAMERA_INDEX", 0)
    USTREAMER_STREAM_URL: str = (
        _env("USTREAMER_STREAM_URL", "http://127.0.0.1:8080/stream")
        or "http://127.0.0.1:8080/stream"
    )
    USTREAMER_SNAPSHOT_URL: str = (
        _env("USTREAMER_SNAPSHOT_URL", "http://127.0.0.1:8080/snapshot")
        or "http://127.0.0.1:8080/snapshot"
    )

    TEMP_MIN: float = _env_float("TEMP_MIN", 18.0)
    TEMP_MAX: float = _env_float("TEMP_MAX", 26.0)
    HUM_MIN: float = _env_float("HUM_MIN", 40.0)
    HUM_MAX: float = _env_float("HUM_MAX", 60.0)

    API_HOST: str = _env("API_HOST", "0.0.0.0") or "0.0.0.0"
    API_PORT: int = _env_int("API_PORT", 8000)
    CORS_ORIGINS: str = _env("CORS_ORIGINS", "*") or "*"


settings = Settings()
