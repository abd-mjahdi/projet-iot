"""Every 15 min: snapshot → TFLite (temp file, overwritten). Once a day: JPEG in DB."""

from __future__ import annotations

import logging
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

_PI_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _PI_DIR.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
if str(_PI_DIR) not in sys.path:
    sys.path.insert(0, str(_PI_DIR))

from config import (  # noqa: E402
    PLANT_ID,
    USTREAMER_SNAPSHOT_URL,
    VISION_INTERVAL_SEC,
)
from db import (  # noqa: E402
    close as close_db,
    connect_local,
    connect_rds,
    insert_photo,
    insert_vision,
    last_mesure,
    list_plante_ids,
    photo_exists_today,
)
from ml.vision_infer import classify_image, load_model  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("vision")

TMP_DIR = _PROJECT_ROOT / "data" / "tmp"


def _grab_snapshot() -> bytes | None:
    try:
        with urllib.request.urlopen(USTREAMER_SNAPSHOT_URL, timeout=8) as resp:
            data = resp.read()
        return data or None
    except Exception as exc:
        log.warning("Snapshot ustreamer: %s", exc)
        return None


def _write_temp(plante_id: int, jpeg: bytes) -> Path:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    path = TMP_DIR / f"vision_plante_{plante_id}.jpg"
    path.write_bytes(jpeg)
    return path


def _climate(plante_id: int) -> tuple[float | None, float | None]:
    row = last_mesure(plante_id)
    if not row:
        return None, None
    t = row.get("temperature")
    h = row.get("humidity")
    return (float(t) if t is not None else None, float(h) if h is not None else None)


def process_plant(plante_id: int) -> None:
    jpeg = _grab_snapshot()
    if not jpeg:
        log.warning("Pas d'image pour plante %s", plante_id)
        return
    tmp = _write_temp(plante_id, jpeg)
    try:
        result = classify_image(tmp)
    except Exception as exc:
        log.warning("Inférence plante %s: %s", plante_id, exc)
        return
    insert_vision(
        plante_id,
        result["label"],
        result["status"],
        result.get("confidence"),
    )
    log.info(
        "Vision plante %s: %s (%s)",
        plante_id,
        result["status"],
        result.get("confidence"),
    )
    temp, hum = _climate(plante_id)
    if not photo_exists_today(plante_id):
        insert_photo(plante_id, jpeg, temp, hum)
        log.info("Photo du jour enregistrée (plante %s, %s octets)", plante_id, len(jpeg))
    # temp file stays, overwritten next round — never archived


def main() -> None:
    log.info("Vision — snapshot %s, intervalle %.0fs", USTREAMER_SNAPSHOT_URL, VISION_INTERVAL_SEC)
    connect_local()
    connect_rds()
    try:
        load_model()
    except Exception as exc:
        log.error("Modèle TFLite: %s — placez ml/models/plant_model.tflite", exc)
        raise
    try:
        while True:
            ids = list_plante_ids() or [PLANT_ID]
            for pid in ids:
                try:
                    process_plant(pid)
                except Exception as exc:
                    log.warning("Plante %s: %s", pid, exc)
            time.sleep(max(30.0, VISION_INTERVAL_SEC))
    except KeyboardInterrupt:
        log.info("Arrêt vision.")
    finally:
        close_db()


if __name__ == "__main__":
    main()
