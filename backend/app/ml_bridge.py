"""Bridge to ml/predict.py — never crash the API if the model is missing."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from typing import Any

from .config import settings
from .db import get_local, to_float, to_iso

logger = logging.getLogger(__name__)

DEFAULT_TRAINED_ON = "UCI Occupancy Detection (public)"
UNTRAINED_MSG = (
    "Modèle non entraîné — fichiers absents. Exécutez python ml/train.py"
)
MODELS_DIR = settings.PROJECT_ROOT / "ml" / "models"
META_PATH = MODELS_DIR / "meta.json"
MODEL_FILES = (
    MODELS_DIR / "modele_temp.joblib",
    MODELS_DIR / "modele_hum.joblib",
)


def _ensure_ml_on_path() -> None:
    root = str(settings.PROJECT_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)


def models_present() -> bool:
    return all(p.is_file() for p in MODEL_FILES)


def read_trained_on() -> str:
    if not META_PATH.is_file():
        return DEFAULT_TRAINED_ON
    try:
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        trained = meta.get("trained_on")
        if isinstance(trained, str) and trained.strip():
            return trained.strip()
    except Exception as exc:
        logger.warning("Lecture meta.json impossible: %s", exc)
    return DEFAULT_TRAINED_ON


def load_recent_mesures(plante_id: int, limit: int = 400) -> list[dict[str, Any]]:
    with get_local() as cur:
        cur.execute(
            """
            SELECT datee, temperature, humidity
            FROM mesures
            WHERE plante_id = %s
            ORDER BY datee DESC
            LIMIT %s
            """,
            (plante_id, limit),
        )
        rows = cur.fetchall() or []
    rows.reverse()
    return [
        {
            "datee": to_iso(row["datee"]) or row["datee"],
            "temperature": to_float(row["temperature"]),
            "humidity": to_float(row["humidity"]),
        }
        for row in rows
        if row.get("temperature") is not None and row.get("humidity") is not None
    ]


def _normalize_points(raw: Any) -> list[dict[str, Any]]:
    if not raw:
        return []
    points: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        horizon = item.get("horizon_hours")
        temp = to_float(item.get("temperature"))
        hum = to_float(item.get("humidity"))
        if horizon is None or temp is None or hum is None:
            continue
        points.append(
            {
                "horizon_hours": int(horizon),
                "temperature": round(temp, 2),
                "humidity": round(hum, 2),
            }
        )
    points.sort(key=lambda p: p["horizon_hours"])
    return points


def predict_for_plant(plante_id: int) -> dict[str, Any]:
    """Load last 400 mesures and return 6 horizons via ml.predict.predict_next_6h.

    If model files or the ml package are missing: points=[] and an explanatory trained_on.
    """
    if not models_present():
        logger.info("Fichiers modèle absents dans %s", MODELS_DIR)
        return {"trained_on": UNTRAINED_MSG, "points": []}

    _ensure_ml_on_path()
    try:
        from ml.predict import predict_next_6h  # type: ignore
    except Exception as exc:
        logger.warning("Import ml.predict impossible: %s", exc)
        return {"trained_on": UNTRAINED_MSG, "points": []}

    mesures = load_recent_mesures(plante_id, limit=400)
    trained_on = read_trained_on()
    try:
        raw = predict_next_6h(mesures)
    except Exception:
        logger.exception("predict_next_6h a levé une exception")
        return {"trained_on": trained_on, "points": []}

    if raw is None:
        return {"trained_on": trained_on, "points": []}
    return {"trained_on": trained_on, "points": _normalize_points(raw)}


def cache_predictions(plante_id: int, points: list[dict[str, Any]], generated_at: datetime) -> None:
    """Insert a prediction batch into local MariaDB only."""
    if not points:
        return
    try:
        with get_local() as cur:
            for point in points:
                cur.execute(
                    """
                    INSERT INTO predictions
                        (plante_id, generated_at, horizon_hours, temperature, humidity)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        plante_id,
                        generated_at,
                        int(point["horizon_hours"]),
                        float(point["temperature"]),
                        float(point["humidity"]),
                    ),
                )
    except Exception:
        logger.exception("Cache predictions (local) échoué")
