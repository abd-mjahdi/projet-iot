"""MariaDB local = source of truth. RDS is ping-only for the health check."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterator

import pymysql
from pymysql.cursors import DictCursor

from .config import settings

logger = logging.getLogger(__name__)

_CONNECT_KW = {
    "charset": "utf8mb4",
    "cursorclass": DictCursor,
    "autocommit": False,
}


def _local_conn() -> pymysql.connections.Connection:
    return pymysql.connect(
        host=settings.LOCAL_DB_HOST,
        port=settings.LOCAL_DB_PORT,
        user=settings.LOCAL_DB_USER,
        password=settings.LOCAL_DB_PASSWORD,
        database=settings.LOCAL_DB_NAME,
        connect_timeout=5,
        **_CONNECT_KW,
    )


def _rds_conn() -> pymysql.connections.Connection:
    return pymysql.connect(
        host=settings.RDS_HOST,
        port=settings.RDS_PORT,
        user=settings.RDS_USER,
        password=settings.RDS_PASSWORD,
        database=settings.RDS_NAME,
        connect_timeout=1,
        **_CONNECT_KW,
    )


@contextmanager
def get_local() -> Iterator[DictCursor]:
    """Yield a DictCursor on the local MariaDB. Commits on success."""
    conn = _local_conn()
    try:
        cur = conn.cursor()
        try:
            yield cur
            conn.commit()
        finally:
            cur.close()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ping_local() -> bool:
    try:
        with get_local() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return True
    except Exception as exc:
        logger.warning("MariaDB local injoignable: %s", exc)
        return False


def rds_configured() -> bool:
    """True only with a real RDS host + password. Placeholder .env is off."""
    host = (settings.RDS_HOST or "").strip().lower()
    password = (settings.RDS_PASSWORD or "").strip()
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


def ping_rds() -> bool:
    """Optional. Never used for GET data. Never block the dashboard."""
    if not rds_configured():
        return False
    return False


def to_iso(value: Any) -> str | None:
    """Serialize MariaDB DATETIME as an ISO-8601 string."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds")
    return str(value)


def to_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, float):
        return value
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def fetch_plant(cur: DictCursor, plant_id: int) -> dict | None:
    cur.execute(
        "SELECT id, nom, espece, lieu FROM plantes WHERE id = %s",
        (plant_id,),
    )
    row = cur.fetchone()
    if not row:
        return None
    return {
        "id": int(row["id"]),
        "nom": row["nom"],
        "espece": row["espece"],
        "lieu": row["lieu"],
    }
