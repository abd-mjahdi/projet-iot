"""GET /api/camera/{id} — MJPEG from the USB webcam."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, StreamingResponse

from ..camera import mjpeg_generator, snapshot_jpeg
from ..db import fetch_plant, get_local

router = APIRouter()


def _require_plant(plant_id: int) -> dict:
    with get_local() as cur:
        plant = fetch_plant(cur, plant_id)
    if plant is None:
        raise HTTPException(status_code=404, detail="Plante introuvable")
    return plant


@router.get("/camera/{plant_id}")
def camera_stream(plant_id: int) -> StreamingResponse:
    _require_plant(plant_id)
    return StreamingResponse(
        mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


@router.get("/camera/{plant_id}/snapshot")
def camera_snapshot(plant_id: int):
    """One JPEG frame. 503 JSON if the USB camera cannot be opened."""
    _require_plant(plant_id)
    jpeg = snapshot_jpeg()
    if jpeg is None:
        raise HTTPException(status_code=503, detail="camera unavailable")
    return Response(content=jpeg, media_type="image/jpeg")
