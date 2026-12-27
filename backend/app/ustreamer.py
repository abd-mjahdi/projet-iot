"""Talk to ustreamer (live MJPEG on :8080)."""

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


def proxy_stream() -> Generator[bytes, None, None]:
    url = settings.USTREAMER_STREAM_URL
    req = urllib.request.Request(url, headers={"Accept": "*/*"})
    try:
        resp = urllib.request.urlopen(req, timeout=10)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log.warning("Flux ustreamer indisponible (%s): %s", url, exc)
        return
    try:
        sock = getattr(getattr(resp, "fp", None), "raw", None)
        sock = getattr(sock, "_sock", None)
        if sock is not None:
            sock.settimeout(None)
        while True:
            chunk = resp.read(4096)
            if not chunk:
                break
            yield chunk
    finally:
        resp.close()
