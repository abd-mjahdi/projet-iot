"""Talk to ustreamer (MJPEG :8080)."""

from __future__ import annotations

import logging
import urllib.error
import urllib.request
from typing import Generator

from .config import settings

log = logging.getLogger(__name__)


def snapshot_jpeg() -> bytes | None:
    url = settings.USTREAMER_SNAPSHOT_URL
    try:
        with urllib.request.urlopen(url, timeout=8) as resp:
            data = resp.read()
        return data or None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log.warning("Snapshot ustreamer échoué (%s): %s", url, exc)
        return None


def stream_available() -> bool:
    jpeg = snapshot_jpeg()
    return bool(jpeg)


def open_ustreamer_stream():
    """Open the MJPEG URL. Caller must close the response."""
    url = settings.USTREAMER_STREAM_URL
    req = urllib.request.Request(url, headers={"Accept": "*/*"})
    resp = urllib.request.urlopen(req, timeout=10)
    sock = getattr(getattr(resp, "fp", None), "raw", None)
    sock = getattr(sock, "_sock", None)
    if sock is not None:
        sock.settimeout(None)
    return resp


def iter_response(resp) -> Generator[bytes, None, None]:
    try:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            yield chunk
    finally:
        resp.close()
