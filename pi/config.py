"""Configuration chargée depuis le .env à la racine du projet."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _env_str(key: str, default: str = "") -> str:
    value = os.getenv(key)
    if value is None:
        return default
    return value.strip()


def _env_int(key: str, default: int) -> int:
    raw = _env_str(key, str(default))
    return int(raw, 0)


def _env_float(key: str, default: float) -> float:
    return float(_env_str(key, str(default)))


# GPIO (BCM) — Raspberry Pi 5
GPIO_DHT: int = _env_int("GPIO_DHT", 4)
GPIO_LED: int = _env_int("GPIO_LED", 17)
GPIO_BUZZER: int = _env_int("GPIO_BUZZER", 27)

# LCD 16x2 I2C PCF8574
LCD_I2C_ADDRESS: int = _env_int("LCD_I2C_ADDRESS", 0x27)
LCD_COLS: int = _env_int("LCD_COLS", 16)
LCD_ROWS: int = _env_int("LCD_ROWS", 2)
LCD_I2C_PORT: int = _env_int("LCD_I2C_PORT", 1)

# Capteur / plante
PLANT_ID: int = _env_int("PLANT_ID", 1)
SAMPLE_INTERVAL_SEC: float = _env_float("SAMPLE_INTERVAL_SEC", 30.0)
TEMP_MIN: float = _env_float("TEMP_MIN", 18.0)
TEMP_MAX: float = _env_float("TEMP_MAX", 26.0)
HUM_MIN: float = _env_float("HUM_MIN", 40.0)
HUM_MAX: float = _env_float("HUM_MAX", 60.0)

# MariaDB local (obligatoire)
LOCAL_DB_HOST: str = _env_str("LOCAL_DB_HOST", "localhost")
LOCAL_DB_PORT: int = _env_int("LOCAL_DB_PORT", 3306)
LOCAL_DB_USER: str = _env_str("LOCAL_DB_USER", "iot")
LOCAL_DB_PASSWORD: str = _env_str("LOCAL_DB_PASSWORD", "Iot#2026")
LOCAL_DB_NAME: str = _env_str("LOCAL_DB_NAME", "iot_db")

# AWS RDS MySQL (optionnel, best-effort)
RDS_HOST: str = _env_str("RDS_HOST", "")
RDS_PORT: int = _env_int("RDS_PORT", 3306)
RDS_USER: str = _env_str("RDS_USER", "admin")
RDS_PASSWORD: str = _env_str("RDS_PASSWORD", "")
RDS_NAME: str = _env_str("RDS_NAME", "iot_db")

# Boucle d'acquisition
PREDICT_EVERY_SEC: float = _env_float("PREDICT_EVERY_SEC", 600.0)
ALERT_COOLDOWN_SEC: float = _env_float("ALERT_COOLDOWN_SEC", 300.0)
BEEP_REMINDER_SEC: float = _env_float("BEEP_REMINDER_SEC", 300.0)
BEEP_DURATION_SEC: float = _env_float("BEEP_DURATION_SEC", 0.2)
LED_BLINK_HZ: float = _env_float("LED_BLINK_HZ", 2.0)
DHT_RETRIES: int = _env_int("DHT_RETRIES", 8)
DHT_RETRY_DELAY_SEC: float = _env_float("DHT_RETRY_DELAY_SEC", 1.5)

USTREAMER_SNAPSHOT_URL: str = _env_str(
    "USTREAMER_SNAPSHOT_URL", "http://127.0.0.1:8080/snapshot"
)
VISION_INTERVAL_SEC: float = _env_float("VISION_INTERVAL_SEC", 900.0)


def rds_configured() -> bool:
    """True only with a real RDS host + password. Placeholder .env is off."""
    host = RDS_HOST.lower().strip()
    password = RDS_PASSWORD.strip()
    if not host or not password:
        return False
    if any(
        token in host
        for token in ("xxxxx", "example.com", "changer", "placeholder", "your-")
    ):
        return False
    if password.lower() in {"changer-moi", "changeme", "password", "xxxxx"}:
        return False
    return True
