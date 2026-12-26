"""Entraîne deux Random Forest (T et H, horizons 1h…6h) et sauve les joblib.

Préférence : jeu public UCI Occupancy Detection.
Si le téléchargement échoue : profil synthétique intérieur (avertissement explicite).
"""

from __future__ import annotations

import json
import logging
import sys
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from joblib import dump

_ML_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _ML_DIR.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from ml.download_dataset import download_and_extract  # noqa: E402

log = logging.getLogger("train")

MODELS_DIR = _ML_DIR / "models"
RAW_DIR = _ML_DIR / "data" / "raw"

LAGS = (1, 2, 3, 6, 12)
ROLLS = (6, 12)
HORIZONS_HOURS = (1, 2, 3, 4, 5, 6)
TRAINED_ON_UCI = "UCI Occupancy Detection (public)"
TRAINED_ON_SYNTH = "profil synthétique intérieur"

FEATURE_NAMES = (
    ["temperature", "humidity", "hour", "dayofweek", "hour_sin", "hour_cos"]
    + [f"temp_lag_{lag}" for lag in LAGS]
    + [f"hum_lag_{lag}" for lag in LAGS]
    + [f"temp_roll_{w}" for w in ROLLS]
    + [f"hum_roll_{w}" for w in ROLLS]
)


def _read_occupancy_file(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if df.empty:
        raise ValueError(f"Fichier vide: {path}")

    # Première colonne parfois un index sans nom.
    unnamed = [c for c in df.columns if str(c).startswith("Unnamed")]
    if unnamed:
        df = df.drop(columns=unnamed)

    lower = {str(c).strip().strip('"').lower(): c for c in df.columns}
    date_candidates = [lower[k] for k in lower if "date" in k or "time" in k]
    # Si le header UCI a avalé l'index entier, la 2e colonne porte vraiment l'horodatage.
    date_candidates.extend(c for c in df.columns if c not in date_candidates)
    date_col = None
    parsed = None
    for candidate in date_candidates:
        trial = pd.to_datetime(df[candidate], errors="coerce")
        if trial.notna().mean() >= 0.8:
            date_col = candidate
            parsed = trial
            break
    temp_col = next((lower[k] for k in lower if "temp" in k), None)
    hum_col = next(
        (lower[k] for k in lower if k == "humidity" or (k.startswith("humid") and "ratio" not in k)),
        None,
    )
    if date_col is None or parsed is None or temp_col is None or hum_col is None:
        raise ValueError(
            f"Colonnes date/Temperature/Humidity introuvables dans {path.name}: {list(df.columns)}"
        )
    out = pd.DataFrame(
        {
            "datetime": parsed,
            "temperature": pd.to_numeric(df[temp_col], errors="coerce"),
            "humidity": pd.to_numeric(df[hum_col], errors="coerce"),
        }
    )
    return out.dropna()


def load_occupancy(raw_dir: Path) -> pd.DataFrame:
    files = sorted(
        p
        for p in raw_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in {".txt", ".csv"}
    )
    if not files:
        raise FileNotFoundError(f"Aucun CSV/TXT dans {raw_dir}")
    frames = []
    for path in files:
        try:
            frames.append(_read_occupancy_file(path))
            log.info("Chargé %s (%s lignes)", path.name, len(frames[-1]))
        except Exception as exc:
            log.warning("Ignore %s: %s", path.name, exc)
    if not frames:
        raise RuntimeError("Impossible de lire les fichiers Occupancy.")
    df = pd.concat(frames, ignore_index=True)
    df = df.dropna().drop_duplicates(subset=["datetime"]).sort_values("datetime")
    df = df.set_index("datetime")
    return df


def _median_seconds(df: pd.DataFrame) -> float:
    diffs = df.index.to_series().diff().dt.total_seconds().dropna()
    if diffs.empty:
        return 60.0
    return float(diffs.median())


def resample_series(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Aligne la série. Occupancy ~1 min → moyennes 5 min (lags plus utiles en 6 h)."""
    median_sec = _median_seconds(df)
    log.info("Intervalle médian du dataset: %.1f s", median_sec)
    if median_sec < 150:
        out = df.resample("5min").mean().dropna(how="any")
        step_sec = 300
        log.info("Rééchantillonnage en moyennes 5 min (%s points).", len(out))
    else:
        step_sec = int(round(median_sec))
        out = df.copy()
    return out, step_sec


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    hours = out.index.hour.astype(float)
    out["hour"] = hours
    out["dayofweek"] = out.index.dayofweek.astype(float)
    out["hour_sin"] = np.sin(2 * np.pi * hours / 24.0)
    out["hour_cos"] = np.cos(2 * np.pi * hours / 24.0)
    return out


def add_lag_roll_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for lag in LAGS:
        out[f"temp_lag_{lag}"] = out["temperature"].shift(lag)
        out[f"hum_lag_{lag}"] = out["humidity"].shift(lag)
    for window in ROLLS:
        out[f"temp_roll_{window}"] = out["temperature"].rolling(window).mean()
        out[f"hum_roll_{window}"] = out["humidity"].rolling(window).mean()
    return out


def build_xy(
    df: pd.DataFrame, step_sec: int
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    steps_per_hour = max(1, int(round(3600 / step_sec)))
    horizon_steps = [h * steps_per_hour for h in HORIZONS_HOURS]
    log.info("Pas = %s s → horizons en steps %s", step_sec, horizon_steps)

    featured = add_time_features(df)
    featured = add_lag_roll_features(featured)

    y_temp = pd.DataFrame(index=featured.index)
    y_hum = pd.DataFrame(index=featured.index)
    for hours, steps in zip(HORIZONS_HOURS, horizon_steps):
        y_temp[f"t_plus_{hours}h"] = featured["temperature"].shift(-steps)
        y_hum[f"h_plus_{hours}h"] = featured["humidity"].shift(-steps)

    X = featured[list(FEATURE_NAMES)]
    mask = X.notna().all(axis=1) & y_temp.notna().all(axis=1) & y_hum.notna().all(axis=1)
    return X.loc[mask], y_temp.loc[mask], y_hum.loc[mask]


def chronological_split(
    X: pd.DataFrame, y_temp: pd.DataFrame, y_hum: pd.DataFrame, train_ratio: float = 0.8
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    n = len(X)
    cut = max(1, int(n * train_ratio))
    return (
        X.iloc[:cut],
        X.iloc[cut:],
        y_temp.iloc[:cut],
        y_temp.iloc[cut:],
        y_hum.iloc[:cut],
        y_hum.iloc[cut:],
    )


def _rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def evaluate(
    name: str,
    y_true: pd.DataFrame,
    y_pred: np.ndarray,
) -> dict[str, dict[str, float]]:
    metrics: dict[str, dict[str, float]] = {}
    print(f"\n=== {name} ===")
    for i, hours in enumerate(HORIZONS_HOURS):
        yt = y_true.iloc[:, i].to_numpy()
        yp = y_pred[:, i]
        mae = float(mean_absolute_error(yt, yp))
        rmse = _rmse(yt, yp)
        metrics[f"{hours}h"] = {"mae": round(mae, 4), "rmse": round(rmse, 4)}
        print(f"  +{hours}h  MAE={mae:.3f}  RMSE={rmse:.3f}")
    return metrics


def _fit_forest(X_train: pd.DataFrame, y_train: pd.DataFrame) -> RandomForestRegressor:
    model = RandomForestRegressor(
        n_estimators=80,
        max_depth=12,
        n_jobs=-1,
        random_state=42,
    )
    model.fit(X_train, y_train)
    return model


def synthetic_indoor(days: int = 10, freq: str = "1min") -> pd.DataFrame:
    """Série T/H intérieure réaliste — UNIQUEMENT si UCI est inaccessible."""
    idx = pd.date_range("2024-01-01", periods=days * 24 * 60, freq=freq)
    hour = idx.hour + idx.minute / 60.0
    # Pic de chaleur en après-midi, humidité un peu inverse.
    diurnal = np.sin(2 * np.pi * (hour - 15.0) / 24.0)
    rng = np.random.default_rng(42)
    temp = 21.5 + 2.8 * diurnal + rng.normal(0, 0.25, size=len(idx))
    hum = 48.0 - 6.0 * diurnal + rng.normal(0, 1.2, size=len(idx))
    hum = np.clip(hum, 20.0, 80.0)
    return pd.DataFrame({"temperature": temp, "humidity": hum}, index=idx)


def _print_synth_warning() -> None:
    banner = (
        "\n"
        "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!\n"
        "ATTENTION : le téléchargement UCI Occupancy a échoué.\n"
        "Entraînement sur un PROFIL SYNTHÉTIQUE INTÉRIEUR.\n"
        "Ce n'est PAS le dataset public, ce n'est PAS le DHT11.\n"
        "meta.json → trained_on = 'profil synthétique intérieur'\n"
        "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!\n"
    )
    print(banner)
    log.warning(banner.strip())


def load_training_frame() -> tuple[pd.DataFrame, str]:
    try:
        raw = download_and_extract(RAW_DIR)
        df = load_occupancy(raw)
        if df.empty:
            raise RuntimeError("Dataset Occupancy vide après lecture.")
        return df, TRAINED_ON_UCI
    except Exception as exc:
        print(f"\nERREUR téléchargement / lecture UCI: {exc}\n")
        _print_synth_warning()
        return synthetic_indoor(), TRAINED_ON_SYNTH


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    warnings.filterwarnings("ignore", category=FutureWarning)

    df, trained_on = load_training_frame()
    log.info("Points bruts: %s | source: %s", len(df), trained_on)
    df, step_sec = resample_series(df)
    X, y_temp, y_hum = build_xy(df, step_sec)
    if len(X) < 200:
        print(
            f"ERREUR: trop peu d'échantillons après features/dropna ({len(X)}).",
            file=sys.stderr,
        )
        return 1

    X_tr, X_te, yt_tr, yt_te, yh_tr, yh_te = chronological_split(X, y_temp, y_hum)
    log.info("Train %s / test %s (split chronologique 80/20, pas de shuffle)", len(X_tr), len(X_te))

    log.info("Fit RandomForest température…")
    model_temp = _fit_forest(X_tr, yt_tr)
    log.info("Fit RandomForest humidité…")
    model_hum = _fit_forest(X_tr, yh_tr)

    pred_t = model_temp.predict(X_te)
    pred_h = model_hum.predict(X_te)
    metrics = {
        "temperature": evaluate("Température (°C)", yt_te, pred_t),
        "humidity": evaluate("Humidité (%)", yh_te, pred_h),
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = MODELS_DIR / "modele_temp.joblib"
    hum_path = MODELS_DIR / "modele_hum.joblib"
    dump(model_temp, temp_path)
    dump(model_hum, hum_path)

    meta: dict[str, Any] = {
        "feature_names": list(FEATURE_NAMES),
        "horizons_hours": list(HORIZONS_HOURS),
        "lags": list(LAGS),
        "rolls": list(ROLLS),
        "sample_interval_sec": step_sec,
        "trained_on": trained_on,
        "n_train": int(len(X_tr)),
        "n_test": int(len(X_te)),
        "metrics": metrics,
        "model": {
            "type": "RandomForestRegressor",
            "n_estimators": 80,
            "max_depth": 12,
        },
    }
    meta_path = MODELS_DIR / "meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSauvé:\n  {temp_path}\n  {hum_path}\n  {meta_path}")
    print(f"trained_on = {trained_on}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
