"""Boucle d'acquisition DHT11 → MariaDB/RDS, LCD, LED, buzzer, prévisions ML.

Usage (depuis la racine du projet, sur le Raspberry Pi) :
    python pi/acquisition.py
"""

from __future__ import annotations

import logging
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

_PI_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _PI_DIR.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
if str(_PI_DIR) not in sys.path:
    sys.path.insert(0, str(_PI_DIR))

from config import (  # noqa: E402
    ALERT_COOLDOWN_SEC,
    BEEP_REMINDER_SEC,
    HUM_MAX,
    HUM_MIN,
    PLANT_ID,
    PREDICT_EVERY_SEC,
    SAMPLE_INTERVAL_SEC,
    TEMP_MAX,
    TEMP_MIN,
)
from db import (  # noqa: E402
    close as close_db,
    connect_local,
    connect_rds,
    fetch_latest_prediction_1h,
    fetch_recent_mesures,
    insert_alerte,
    insert_mesure,
    insert_predictions,
    last_alerte_datetime,
)
from hardware import (  # noqa: E402
    beep,
    close_hardware,
    init_hardware,
    lcd_write,
    read_dht11,
    set_alarm,
    set_ok,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("acquisition")

try:
    from ml.predict import load_models, predict_next_6h
except Exception as _ml_import_exc:  # noqa: BLE001
    load_models = None  # type: ignore[assignment]
    predict_next_6h = None  # type: ignore[assignment]
    log.warning(
        "ML non chargé (%s) — les mesures DHT s'écrivent quand même.",
        _ml_import_exc,
    )


def _in_range(temperature: float, humidity: float) -> tuple[bool, bool, bool]:
    temp_ok = TEMP_MIN <= temperature <= TEMP_MAX
    hum_ok = HUM_MIN <= humidity <= HUM_MAX
    return temp_ok, hum_ok, temp_ok and hum_ok


def _alert_allowed(plante_id: int, type_: str, now: datetime) -> bool:
    last = last_alerte_datetime(plante_id, type_)
    if last is None:
        return True
    return (now - last) >= timedelta(seconds=ALERT_COOLDOWN_SEC)


def _maybe_insert_alertes(
    plante_id: int,
    temperature: float,
    humidity: float,
    temp_ok: bool,
    hum_ok: bool,
    now: datetime,
) -> None:
    if not temp_ok and _alert_allowed(plante_id, "temperature", now):
        insert_alerte(
            plante_id,
            "temperature",
            f"Température hors plage : {temperature:.1f} °C "
            f"(plage {TEMP_MIN:.0f}–{TEMP_MAX:.0f} °C)",
            temperature,
            now,
        )
        log.warning("Alerte température: %.1f °C", temperature)
    if not hum_ok and _alert_allowed(plante_id, "humidity", now):
        insert_alerte(
            plante_id,
            "humidity",
            f"Humidité hors plage : {humidity:.0f} % "
            f"(plage {HUM_MIN:.0f}–{HUM_MAX:.0f} %)",
            humidity,
            now,
        )
        log.warning("Alerte humidité: %.0f %%", humidity)


def _lcd_lines(temperature: float, humidity: float) -> tuple[str, str]:
    line1 = f"T:{temperature:.1f}C H:{humidity:.0f}%"
    pred = fetch_latest_prediction_1h(PLANT_ID)
    if pred is None:
        line2 = "Entrainement"
    else:
        line2 = f"Pred 1h {pred:.1f}C"
    return line1, line2


def _run_predictions() -> None:
    if load_models is None or predict_next_6h is None:
        return
    recent = fetch_recent_mesures(PLANT_ID)
    points = predict_next_6h(recent)
    if not points:
        log.info("Prévision ML indisponible (modèle ou historique).")
        return
    insert_predictions(points, PLANT_ID)
    log.info(
        "Prévisions enregistrées: %s",
        ", ".join(
            f"+{p['horizon_hours']}h T={p['temperature']:.1f} H={p['humidity']:.0f}"
            for p in points
        ),
    )


def main() -> None:
    log.info("Démarrage acquisition — plante %s, intervalle %.0fs", PLANT_ID, SAMPLE_INTERVAL_SEC)
    connect_local()
    connect_rds()
    try:
        init_hardware()
    except Exception as exc:
        log.error("Matériel DHT indisponible: %s", exc)
        raise
    if load_models is not None:
        try:
            load_models()
        except Exception as exc:
            log.warning("ML indisponible (%s) — LCD: Entrainement", exc)
    lcd_write("Plant Monitor", "Demarrage...")

    was_out_of_range = False
    last_reminder: datetime | None = None
    last_predict: datetime | None = None

    try:
        while True:
            cycle_start = time.monotonic()
            now = datetime.now()
            try:
                temperature, humidity = read_dht11()
            except Exception as exc:
                log.warning("Lecture DHT11 ignorée ce cycle: %s", exc)
                time.sleep(SAMPLE_INTERVAL_SEC)
                continue

            log.info("Mesure T=%.1f °C H=%.0f %%", temperature, humidity)
            try:
                insert_mesure(PLANT_ID, temperature, humidity, now)
            except Exception as exc:
                log.error("Insert mesure local échoué: %s", exc)

            temp_ok, hum_ok, ok = _in_range(temperature, humidity)
            if not ok:
                set_alarm()
                _maybe_insert_alertes(PLANT_ID, temperature, humidity, temp_ok, hum_ok, now)
                if not was_out_of_range:
                    beep()
                    last_reminder = now
                    log.info("Entrée hors plage — bip")
                elif last_reminder is None or (now - last_reminder) >= timedelta(
                    seconds=BEEP_REMINDER_SEC
                ):
                    beep()
                    last_reminder = now
                    log.info("Rappel hors plage — bip")
                was_out_of_range = True
            else:
                set_ok()
                was_out_of_range = False
                last_reminder = None

            if last_predict is None or (now - last_predict) >= timedelta(seconds=PREDICT_EVERY_SEC):
                try:
                    _run_predictions()
                    last_predict = now
                except Exception as exc:
                    log.warning("Prévision ML: %s", exc)

            try:
                line1, line2 = _lcd_lines(temperature, humidity)
                lcd_write(line1, line2)
            except Exception as exc:
                log.warning("LCD: %s", exc)

            elapsed = time.monotonic() - cycle_start
            time.sleep(max(0.0, SAMPLE_INTERVAL_SEC - elapsed))
    except KeyboardInterrupt:
        log.info("Arrêt demandé (Ctrl+C).")
    finally:
        try:
            set_ok()
            lcd_write("Acquisition", "Arret")
        except Exception:
            pass
        close_hardware()
        close_db()
        log.info("Acquisition arrêtée.")


if __name__ == "__main__":
    main()
