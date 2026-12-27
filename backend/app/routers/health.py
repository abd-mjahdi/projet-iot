"""GET /api/health"""

from __future__ import annotations

from fastapi import APIRouter

from ..db import ping_local

router = APIRouter()


@router.get("/health")
def health() -> dict:
    db_local = ping_local()
    return {
        "ok": db_local,
        "db_local": db_local,
        "db_rds": False,
        "camera": None,
    }
