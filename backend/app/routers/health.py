"""GET /api/health"""

from __future__ import annotations

from fastapi import APIRouter

from ..db import ping_local, ping_rds
from ..ustreamer import stream_available

router = APIRouter()


@router.get("/health")
def health() -> dict:
    db_local = ping_local()
    db_rds = ping_rds()
    camera = stream_available()
    return {
        "ok": db_local,
        "db_local": db_local,
        "db_rds": db_rds,
        "camera": camera,
    }
