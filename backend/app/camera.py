"""USB webcam — real OpenCV capture, no fake sensor frames."""

from __future__ import annotations

import logging
import time
from typing import Generator, Optional

import cv2
import numpy as np

from .config import settings

logger = logging.getLogger(__name__)

JPEG_QUALITY = [int(cv2.IMWRITE_JPEG_QUALITY), 80]
BOUNDARY = b"frame"


def _try_open(index: int, backend: Optional[int] = None) -> Optional[cv2.VideoCapture]:
    cap = cv2.VideoCapture(index) if backend is None else cv2.VideoCapture(index, backend)
    if cap is not None and cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        return cap
    if cap is not None:
        cap.release()
    return None


def open_capture() -> Optional[cv2.VideoCapture]:
    """Open CAMERA_INDEX. Tries default, V4L2 (Pi), then DirectShow (Windows)."""
    index = settings.CAMERA_INDEX
    cap = _try_open(index)
    if cap is not None:
        return cap
    if hasattr(cv2, "CAP_V4L2"):
        cap = _try_open(index, cv2.CAP_V4L2)
        if cap is not None:
            return cap
    if hasattr(cv2, "CAP_DSHOW"):
        cap = _try_open(index, cv2.CAP_DSHOW)
        if cap is not None:
            return cap
    logger.warning("Caméra indisponible (index=%s)", index)
    return None


def camera_available() -> bool:
    cap = open_capture()
    if cap is None:
        return False
    cap.release()
    return True


def _placeholder_jpeg() -> bytes:
    """Small JPEG so an <img> MJPEG tag does not stay blank if the cam is missing."""
    img = np.zeros((360, 640, 3), dtype=np.uint8)
    img[:] = (30, 45, 30)
    cv2.putText(
        img,
        "Camera indisponible",
        (70, 190),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.1,
        (200, 220, 200),
        2,
        cv2.LINE_AA,
    )
    ok, buf = cv2.imencode(".jpg", img, JPEG_QUALITY)
    if not ok:
        return b""
    return buf.tobytes()


def _encode_jpeg(frame: np.ndarray) -> bytes | None:
    ok, buf = cv2.imencode(".jpg", frame, JPEG_QUALITY)
    if not ok:
        return None
    return buf.tobytes()


def _mjpeg_part(jpeg: bytes) -> bytes:
    return (
        b"--" + BOUNDARY + b"\r\n"
        b"Content-Type: image/jpeg\r\n"
        b"Content-Length: " + str(len(jpeg)).encode("ascii") + b"\r\n"
        b"\r\n" + jpeg + b"\r\n"
    )


def snapshot_jpeg() -> bytes | None:
    """One real frame, or None if the camera cannot be opened."""
    cap = open_capture()
    if cap is None:
        return None
    try:
        ok, frame = cap.read()
        if not ok or frame is None:
            return None
        return _encode_jpeg(frame)
    finally:
        cap.release()


def mjpeg_generator() -> Generator[bytes, None, None]:
    """Yield MJPEG parts from the USB webcam.

    If open fails: log, yield a placeholder JPEG if possible, then stop.
    No synthetic plant/sensor frames.
    """
    cap = open_capture()
    if cap is None:
        placeholder = _placeholder_jpeg()
        if placeholder:
            yield _mjpeg_part(placeholder)
        return

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                logger.warning("Lecture caméra échouée — fin du flux MJPEG")
                break
            jpeg = _encode_jpeg(frame)
            if jpeg is None:
                continue
            yield _mjpeg_part(jpeg)
            time.sleep(0.08)
    except GeneratorExit:
        raise
    except Exception:
        logger.exception("Erreur flux MJPEG")
    finally:
        cap.release()
        logger.info("Caméra libérée")
