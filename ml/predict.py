"""Inférence 1h…6h à partir des mesures récentes (jamais de crash appelant)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from joblib import load

log = logging.getLogger(__name__)

ML_DIR = Path(__file__).resolve().parent
MODELS_DIR = ML_DIR / "models"
TEMP_PATH = MODELS_DIR / "modele_temp.joblib"
HUM_PATH = MODELS_DIR / "modele_hum.joblib"
META_PATH = MODELS_DIR / "meta.json"

_cache: dict[str, Any] | None = None


def load_models() -> dict[str, Any]:
    """Charge les deux forêts + meta.json (cache processus)."""
    global _cache
    if _cache is not None:
        return _cache
    if not TEMP_PATH.exists() or not HUM_PATH.exists() or not META_PATH.exists():
        raise FileNotFoundError(
            f"Modèles absents dans {MODELS_DIR} — lancer `python ml/train.py`."
        )
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    _cache = {
        "temp": load(TEMP_PATH),
        "hum": load(HUM_PATH),
        "meta": meta,
    }
    log.info(
        "Modèles chargés (%s, horizons %s)",
        meta.get("trained_on"),
        meta.get("horizons_hours"),
    )
    return _cache


def _as_datetime(value: Any) -> pd.Timestamp | None:
    ts = pd.to_datetime(value, errors="coerce")
    if pd.isna(ts):
        return None
    return pd.Timestamp(ts)


def _mesures_to_frame(recent_mesures: list[dict[str, Any]]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for item in recent_mesures or []:
        when = _as_datetime(item.get("datee") or item.get("datetime"))
        try:
            temp = float(item["temperature"])
            hum = float(item["humidity"])
        except (KeyError, TypeError, ValueError):
            continue
        if when is None:
            continue
        rows.append({"datetime": when, "temperature": temp, "humidity": hum})
    if not rows:
        return pd.DataFrame(columns=["temperature", "humidity"])
    df = pd.DataFrame(rows).drop_duplicates(subset=["datetime"]).sort_values("datetime")
    return df.set_index("datetime")


def _feature_row(
    series: pd.DataFrame,
    meta: dict[str, Any],
    now: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Construit une ligne de features ; lags manquants = dernière T/H connue."""
    feature_names: list[str] = list(meta.get("feature_names") or [])
    lags = list(meta.get("lags") or [1, 2, 3, 6, 12])
    rolls = list(meta.get("rolls") or [6, 12])
    step_sec = int(meta.get("sample_interval_sec") or 300)

    work = series.copy()
    if work.empty:
        raise ValueError("aucune mesure")

    last_t = float(work["temperature"].iloc[-1])
    last_h = float(work["humidity"].iloc[-1])
    freq = pd.Timedelta(seconds=step_sec)
    work = work.resample(freq).mean()
    work["temperature"] = work["temperature"].ffill()
    work["humidity"] = work["humidity"].ffill()
    work = work.dropna(how="any")
    if work.empty:
        idx = pd.Timestamp.now() if now is None else now
        work = pd.DataFrame(
            {"temperature": [last_t], "humidity": [last_h]},
            index=pd.DatetimeIndex([idx]),
        )

    stamp = work.index[-1] if now is None else now
    hour = float(stamp.hour) + float(stamp.minute) / 60.0
    values: dict[str, float] = {
        "temperature": last_t,
        "humidity": last_h,
        "hour": float(stamp.hour),
        "dayofweek": float(stamp.dayofweek),
        "hour_sin": float(np.sin(2 * np.pi * hour / 24.0)),
        "hour_cos": float(np.cos(2 * np.pi * hour / 24.0)),
    }

    temps = work["temperature"].to_numpy(dtype=float)
    hums = work["humidity"].to_numpy(dtype=float)

    def _lag(arr: np.ndarray, lag: int, fill: float) -> float:
        if len(arr) > lag:
            val = arr[-(lag + 1)]
            return fill if np.isnan(val) else float(val)
        return fill

    def _roll(arr: np.ndarray, window: int, fill: float) -> float:
        if len(arr) == 0:
            return fill
        chunk = arr[-window:]
        chunk = chunk[~np.isnan(chunk)]
        if chunk.size == 0:
            return fill
        return float(chunk.mean())

    for lag in lags:
        values[f"temp_lag_{lag}"] = _lag(temps, lag, last_t)
        values[f"hum_lag_{lag}"] = _lag(hums, lag, last_h)
    for window in rolls:
        values[f"temp_roll_{window}"] = _roll(temps, window, last_t)
        values[f"hum_roll_{window}"] = _roll(hums, window, last_h)

    if not feature_names:
        feature_names = list(values.keys())
    row = {name: float(values.get(name, last_t if "hum" not in name else last_h)) for name in feature_names}
    return pd.DataFrame([row], columns=feature_names)


def predict_next_6h(
    recent_mesures: list[dict[str, Any]],
) -> list[dict[str, float | int]] | None:
    """Retourne [{horizon_hours, temperature, humidity}, …] ou None (jamais d'exception)."""
    try:
        bundle = load_models()
        meta = bundle["meta"]
        horizons = [int(h) for h in meta.get("horizons_hours") or [1, 2, 3, 4, 5, 6]]
        frame = _mesures_to_frame(recent_mesures)
        if frame.empty:
            log.warning("Prévision: aucune mesure récente — abandon.")
            return None
        features = _feature_row(frame, meta)
        pred_t = np.asarray(bundle["temp"].predict(features), dtype=float).ravel()
        pred_h = np.asarray(bundle["hum"].predict(features), dtype=float).ravel()
        last_t = float(frame["temperature"].iloc[-1])
        last_h = float(frame["humidity"].iloc[-1])
        points: list[dict[str, float | int]] = []
        for i, hours in enumerate(horizons):
            t_hat = float(pred_t[i]) if i < pred_t.size else last_t
            h_hat = float(pred_h[i]) if i < pred_h.size else last_h
            # Garde-fous physiques (extrapolation RF).
            t_hat = float(np.clip(t_hat, 5.0, 45.0))
            h_hat = float(np.clip(h_hat, 0.0, 100.0))
            points.append(
                {
                    "horizon_hours": int(hours),
                    "temperature": round(t_hat, 2),
                    "humidity": round(h_hat, 2),
                }
            )
        return points
    except Exception as exc:
        log.warning("predict_next_6h a échoué: %s", exc)
        return None


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    demo = [
        {
            "datee": pd.Timestamp.now() - pd.Timedelta(minutes=5 * i),
            "temperature": 22.0,
            "humidity": 48.0,
        }
        for i in range(20, 0, -1)
    ]
    print(predict_next_6h(demo))


if __name__ == "__main__":
    main()
