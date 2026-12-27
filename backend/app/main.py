"""FastAPI entrypoint. Production: serve frontend/dist at http://PI:8000/."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .routers import camera as camera_router
from .routers import health as health_router
from .routers import plants as plants_router
from .ustreamer import iter_response, open_ustreamer_stream

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info(
        "API Plant Monitor — root=%s camera_index=%s plages T=[%s,%s] H=[%s,%s]",
        settings.PROJECT_ROOT,
        settings.CAMERA_INDEX,
        settings.TEMP_MIN,
        settings.TEMP_MAX,
        settings.HUM_MIN,
        settings.HUM_MAX,
    )
    yield


app = FastAPI(
    title="Plant Growth Monitoring",
    description="API locale (MariaDB) — Raspberry Pi, sans authentification.",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
if not origins or origins == ["*"]:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(health_router.router, prefix="/api", tags=["health"])
app.include_router(plants_router.router, prefix="/api", tags=["plants"])
app.include_router(camera_router.router, prefix="/api", tags=["camera"])


@app.get("/stream")
def live_stream():
    """http://IP_PI:8000/stream → ustreamer :8080."""
    try:
        resp = open_ustreamer_stream()
    except Exception as exc:
        logger.warning("Flux ustreamer: %s", exc)
        raise HTTPException(status_code=503, detail="camera unavailable") from exc
    media = resp.headers.get("Content-Type") or (
        "multipart/x-mixed-replace; boundary=frame"
    )
    return StreamingResponse(
        iter_response(resp),
        media_type=media,
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

_frontend_dist = settings.PROJECT_ROOT / "frontend" / "dist"
_frontend_assets = _frontend_dist / "assets"
if _frontend_assets.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_frontend_assets)), name="assets")
    logger.info("Frontend statique monté depuis %s", _frontend_dist)
else:
    logger.info("Pas de frontend/dist — API seule (mode dev / Vite proxy)")


@app.get("/{full_path:path}")
def spa_fallback(full_path: str):
    """React Router: /plante/1 must serve index.html, not a 404."""
    if not _frontend_dist.is_dir():
        raise HTTPException(status_code=404, detail="Frontend non compilé (npm run build)")
    if full_path:
        candidate = (_frontend_dist / full_path).resolve()
        try:
            candidate.relative_to(_frontend_dist.resolve())
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        if candidate.is_file():
            return FileResponse(candidate)
    index = _frontend_dist / "index.html"
    if not index.is_file():
        raise HTTPException(status_code=404, detail="index.html introuvable")
    return FileResponse(index)
