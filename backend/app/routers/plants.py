"""Plant, mesures, predictions, stats and alerts — all from local MariaDB."""

from __future__ import annotations

from datetime import datetime
import threading
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pymysql.cursors import DictCursor

from ..config import settings
from ..db import fetch_plant, get_local, to_float, to_iso
from ..ml_bridge import cache_predictions, predict_for_plant, read_trained_on
from ..ustreamer import snapshot_jpeg
from ml.vision_infer import classify_image, load_model

router = APIRouter()
_vision_model_lock = threading.Lock()

CACHE_MINUTES = 15


def _require_plant(cur: DictCursor, plant_id: int) -> dict:
    plant = fetch_plant(cur, plant_id)
    if plant is None:
        raise HTTPException(status_code=404, detail="Plante introuvable")
    return plant


def in_range_temp(temperature: float | None) -> bool | None:
    if temperature is None:
        return None
    return settings.TEMP_MIN <= temperature <= settings.TEMP_MAX


def in_range_hum(humidity: float | None) -> bool | None:
    if humidity is None:
        return None
    return settings.HUM_MIN <= humidity <= settings.HUM_MAX


def comfort_score(temperature: float | None, humidity: float | None) -> int | None:
    """100 if both in range; -15 / °C outside, -2 / RH% outside; clamp 0–100."""
    if temperature is None or humidity is None:
        return None
    score = 100.0
    if temperature < settings.TEMP_MIN:
        score -= (settings.TEMP_MIN - temperature) * 15.0
    elif temperature > settings.TEMP_MAX:
        score -= (temperature - settings.TEMP_MAX) * 15.0
    if humidity < settings.HUM_MIN:
        score -= (settings.HUM_MIN - humidity) * 2.0
    elif humidity > settings.HUM_MAX:
        score -= (humidity - settings.HUM_MAX) * 2.0
    return int(round(max(0.0, min(100.0, score))))


def _empty_current() -> dict:
    return {
        "temperature": None,
        "humidity": None,
        "datee": None,
        "in_range_temp": None,
        "in_range_hum": None,
        "in_range": None,
    }


def _current_from_row(row: dict | None) -> dict:
    if not row:
        return _empty_current()
    temp = to_float(row.get("temperature"))
    hum = to_float(row.get("humidity"))
    irt = in_range_temp(temp)
    irh = in_range_hum(hum)
    in_both = None if irt is None or irh is None else (irt and irh)
    return {
        "temperature": temp,
        "humidity": hum,
        "datee": to_iso(row.get("datee")),
        "in_range_temp": irt,
        "in_range_hum": irh,
        "in_range": in_both,
    }


def _latest_vision(cur: DictCursor, plant_id: int) -> dict | None:
    cur.execute(
        """
        SELECT id, datee, label, status, confidence
        FROM vision
        WHERE plante_id = %s
        ORDER BY datee DESC, id DESC
        LIMIT 1
        """,
        (plant_id,),
    )
    row = cur.fetchone()
    if not row:
        return None
    return {
        "id": int(row["id"]),
        "datee": to_iso(row["datee"]),
        "label": row["label"],
        "status": row["status"],
        "confidence": to_float(row["confidence"]),
        "healthy": str(row["status"]).upper() == "HEALTHY",
    }


def _last_mesure(cur: DictCursor, plant_id: int) -> dict | None:
    cur.execute(
        """
        SELECT id, datee, temperature, humidity
        FROM mesures
        WHERE plante_id = %s
        ORDER BY datee DESC, id DESC
        LIMIT 1
        """,
        (plant_id,),
    )
    return cur.fetchone()


def _ensure_default_plant(cur: DictCursor) -> None:
    cur.execute("SELECT id FROM plantes LIMIT 1")
    if cur.fetchone():
        return
    cur.execute(
        "INSERT INTO plantes (id, nom, espece, lieu) VALUES (1, %s, %s, %s)",
        ("Plante du salon", "Plante d'intérieur", "Salon"),
    )


def _plant_payload(cur: DictCursor, row: dict) -> dict:
    plant_id = int(row["id"])
    current = _current_from_row(_last_mesure(cur, plant_id))
    return {
        "id": plant_id,
        "nom": row["nom"],
        "espece": row["espece"],
        "lieu": row["lieu"],
        "current": current,
        "in_range_temp": current["in_range_temp"],
        "in_range_hum": current["in_range_hum"],
        "in_range": current["in_range"],
        "comfort_score": comfort_score(current["temperature"], current["humidity"]),
    }


@router.get("/plants")
def list_plants() -> list[dict]:
    with get_local() as cur:
        _ensure_default_plant(cur)
        cur.execute("SELECT id, nom, espece, lieu FROM plantes ORDER BY id ASC")
        rows = cur.fetchall() or []
        return [_plant_payload(cur, row) for row in rows]


@router.get("/plants/{plant_id}")
def get_plant(plant_id: int) -> dict:
    with get_local() as cur:
        _ensure_default_plant(cur)
        plant = _require_plant(cur, plant_id)
        current = _current_from_row(_last_mesure(cur, plant_id))
        try:
            vision = _latest_vision(cur, plant_id)
        except Exception:
            vision = None
    score = comfort_score(current["temperature"], current["humidity"])
    return {
        **plant,
        "current": current,
        "in_range_temp": current["in_range_temp"],
        "in_range_hum": current["in_range_hum"],
        "in_range": current["in_range"],
        "comfort_score": score,
        "vision": vision,
    }


@router.get("/plants/{plant_id}/current")
def get_current(plant_id: int) -> dict:
    with get_local() as cur:
        _ensure_default_plant(cur)
        _require_plant(cur, plant_id)
        current = _current_from_row(_last_mesure(cur, plant_id))
    current["comfort_score"] = comfort_score(
        current["temperature"], current["humidity"]
    )
    return current


@router.get("/plants/{plant_id}/mesures")
def get_mesures(
    plant_id: int,
    hours: int = Query(24, ge=1, le=24 * 31),
) -> list[dict]:
    with get_local() as cur:
        _require_plant(cur, plant_id)
        cur.execute(
            """
            SELECT id, datee, temperature, humidity
            FROM mesures
            WHERE plante_id = %s
              AND datee >= DATE_SUB(NOW(), INTERVAL %s HOUR)
            ORDER BY datee ASC
            """,
            (plant_id, hours),
        )
        rows = cur.fetchall() or []
    return [
        {
            "id": int(row["id"]),
            "datee": to_iso(row["datee"]),
            "temperature": to_float(row["temperature"]),
            "humidity": to_float(row["humidity"]),
        }
        for row in rows
    ]


def _cached_predictions(cur: DictCursor, plant_id: int) -> dict | None:
    cur.execute(
        """
        SELECT generated_at, horizon_hours, temperature, humidity
        FROM predictions
        WHERE plante_id = %s
          AND generated_at = (
              SELECT MAX(generated_at)
              FROM predictions
              WHERE plante_id = %s
                AND generated_at >= DATE_SUB(NOW(), INTERVAL %s MINUTE)
          )
        ORDER BY horizon_hours ASC
        """,
        (plant_id, plant_id, CACHE_MINUTES),
    )
    rows = cur.fetchall() or []
    if not rows:
        return None
    generated_at = rows[0]["generated_at"]
    return {
        "generated_at": generated_at,
        "points": [
            {
                "horizon_hours": int(row["horizon_hours"]),
                "temperature": to_float(row["temperature"]),
                "humidity": to_float(row["humidity"]),
            }
            for row in rows
        ],
    }


@router.get("/plants/{plant_id}/predictions")
def get_predictions(plant_id: int) -> dict:
    with get_local() as cur:
        _require_plant(cur, plant_id)
        cached = _cached_predictions(cur, plant_id)
    if cached:
        return {
            "trained_on": read_trained_on(),
            "generated_at": to_iso(cached["generated_at"]),
            "points": cached["points"],
        }

    result = predict_for_plant(plant_id)
    generated_at = datetime.now()
    points = result.get("points") or []
    if points:
        cache_predictions(plant_id, points, generated_at)
    return {
        "trained_on": result.get("trained_on") or read_trained_on(),
        "generated_at": to_iso(generated_at),
        "points": points,
    }


@router.get("/plants/{plant_id}/stats")
def get_stats(
    plant_id: int,
    hours: int = Query(24, ge=1, le=24 * 31),
) -> dict:
    with get_local() as cur:
        _require_plant(cur, plant_id)
        cur.execute(
            """
            SELECT
                COUNT(*) AS count,
                AVG(temperature) AS temp_avg,
                MIN(temperature) AS temp_min,
                MAX(temperature) AS temp_max,
                AVG(humidity) AS hum_avg,
                MIN(humidity) AS hum_min,
                MAX(humidity) AS hum_max,
                AVG(
                    CASE
                        WHEN temperature >= %s AND temperature <= %s
                         AND humidity >= %s AND humidity <= %s
                        THEN 1 ELSE 0
                    END
                ) * 100 AS pct_time_in_range
            FROM mesures
            WHERE plante_id = %s
              AND datee >= DATE_SUB(NOW(), INTERVAL %s HOUR)
            """,
            (
                settings.TEMP_MIN,
                settings.TEMP_MAX,
                settings.HUM_MIN,
                settings.HUM_MAX,
                plant_id,
                hours,
            ),
        )
        agg = cur.fetchone() or {}
        cur.execute(
            """
            SELECT COUNT(*) AS n
            FROM alertes
            WHERE plante_id = %s
              AND datee >= DATE_SUB(NOW(), INTERVAL %s HOUR)
            """,
            (plant_id, hours),
        )
        alerts_row = cur.fetchone() or {}

    count = int(agg.get("count") or 0)
    alerts = int(alerts_row.get("n") or 0)
    if count == 0:
        return {
            "count": 0,
            "temp_avg": None,
            "temp_min": None,
            "temp_max": None,
            "hum_avg": None,
            "hum_min": None,
            "hum_max": None,
            "pct_time_in_range": None,
            "alerts_24h": alerts,
        }

    pct = to_float(agg.get("pct_time_in_range"))
    return {
        "count": count,
        "temp_avg": round(to_float(agg.get("temp_avg")) or 0.0, 2),
        "temp_min": to_float(agg.get("temp_min")),
        "temp_max": to_float(agg.get("temp_max")),
        "hum_avg": round(to_float(agg.get("hum_avg")) or 0.0, 2),
        "hum_min": to_float(agg.get("hum_min")),
        "hum_max": to_float(agg.get("hum_max")),
        "pct_time_in_range": None if pct is None else round(pct, 1),
        "alerts_24h": alerts,
    }


@router.get("/plants/{plant_id}/alerts")
def get_alerts(
    plant_id: int,
    limit: int = Query(50, ge=1, le=500),
) -> list[dict]:
    with get_local() as cur:
        _require_plant(cur, plant_id)
        cur.execute(
            """
            SELECT id, datee, type, message, valeur
            FROM alertes
            WHERE plante_id = %s
            ORDER BY datee DESC, id DESC
            LIMIT %s
            """,
            (plant_id, limit),
        )
        rows = cur.fetchall() or []
    return [
        {
            "id": int(row["id"]),
            "datee": to_iso(row["datee"]),
            "type": row["type"],
            "message": row["message"],
            "valeur": to_float(row["valeur"]),
        }
        for row in rows
    ]


@router.post("/plants/{plant_id}/vision/predict")
def predict_vision_now(plant_id: int) -> dict:
    """Classify a fresh camera snapshot immediately and store the result."""
    with get_local() as cur:
        _require_plant(cur, plant_id)

    jpeg = snapshot_jpeg()
    if not jpeg:
        raise HTTPException(status_code=503, detail="camera unavailable")

    try:
        with NamedTemporaryFile(suffix=".jpg") as image_file:
            image_file.write(jpeg)
            image_file.flush()
            with _vision_model_lock:
                load_model()
                result = classify_image(image_file.name)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"vision inference failed: {exc}") from exc

    detected_at = datetime.now()
    with get_local() as cur:
        cur.execute(
            "INSERT INTO vision (plante_id, datee, label, status, confidence) "
            "VALUES (%s, %s, %s, %s, %s)",
            (
                plant_id,
                detected_at,
                result["label"],
                result["status"],
                result.get("confidence"),
            ),
        )

    return {
        "label": result["label"],
        "status": result["status"],
        "confidence": result.get("confidence"),
        "datee": detected_at.isoformat(timespec="seconds"),
        "healthy": result["status"] == "HEALTHY",
    }


@router.get("/plants/{plant_id}/vision")
def get_vision(plant_id: int) -> dict:
    with get_local() as cur:
        _require_plant(cur, plant_id)
        vision = _latest_vision(cur, plant_id)
    if vision is None:
        return {"status": None, "label": None, "confidence": None, "datee": None, "healthy": None}
    return vision


@router.get("/plants/{plant_id}/photos")
def list_photos(
    plant_id: int,
    limit: int = Query(30, ge=1, le=365),
) -> list[dict]:
    with get_local() as cur:
        _require_plant(cur, plant_id)
        cur.execute(
            """
            SELECT id, datee, jour, temperature, humidity, LENGTH(image_jpeg) AS taille
            FROM photos
            WHERE plante_id = %s
            ORDER BY jour DESC, id DESC
            LIMIT %s
            """,
            (plant_id, limit),
        )
        rows = cur.fetchall() or []
    return [
        {
            "id": int(row["id"]),
            "datee": to_iso(row["datee"]),
            "jour": str(row["jour"]),
            "temperature": to_float(row["temperature"]),
            "humidity": to_float(row["humidity"]),
            "url": f"/api/plants/{plant_id}/photos/{int(row['id'])}/image",
            "taille": int(row["taille"] or 0),
        }
        for row in rows
    ]


@router.get("/plants/{plant_id}/photos/{photo_id}/image")
def get_photo_image(plant_id: int, photo_id: int):
    with get_local() as cur:
        _require_plant(cur, plant_id)
        cur.execute(
            """
            SELECT image_jpeg
            FROM photos
            WHERE id = %s AND plante_id = %s
            """,
            (photo_id, plant_id),
        )
        row = cur.fetchone()
    if not row or row.get("image_jpeg") is None:
        raise HTTPException(status_code=404, detail="Photo introuvable")
    return Response(content=bytes(row["image_jpeg"]), media_type="image/jpeg")

