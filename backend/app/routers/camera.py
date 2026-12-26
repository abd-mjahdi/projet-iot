"""Camera status + snapshot via ustreamer. Live page uses GET /stream on the app."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ..config import settings
from ..ustreamer import snapshot_jpeg, stream_available

router = APIRouter()


@router.get("/camera/status")
def camera_status() -> dict:
    return {
        "ok": stream_available(),
        "stream_url": "/stream",
        "ustreamer": settings.USTREAMER_STREAM_URL,
    }


@router.get("/camera/{plant_id}/snapshot")
def camera_snapshot(plant_id: int):
    jpeg = snapshot_jpeg()
    if jpeg is None:
        raise HTTPException(status_code=503, detail="camera unavailable")
    return Response(content=jpeg, media_type="image/jpeg")
