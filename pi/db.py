"""Double écriture MariaDB local (obligatoire) + AWS RDS (optionnel)."""

from __future__ import annotations

import logging
import threading
from datetime import datetime
from typing import Any

import pymysql
from pymysql.cursors import DictCursor
from pymysql.connections import Connection

from config import (
    LOCAL_DB_HOST,
    LOCAL_DB_NAME,
    LOCAL_DB_PASSWORD,
    LOCAL_DB_PORT,
    LOCAL_DB_USER,
    PLANT_ID,
    RDS_HOST,
    RDS_NAME,
    RDS_PASSWORD,
    RDS_PORT,
    RDS_USER,
    rds_configured,
)

log = logging.getLogger(__name__)

_local: Connection | None = None
_rds: Connection | None = None


def _connect(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    *,
    connect_timeout: int = 8,
    io_timeout: int = 15,
) -> Connection:
    return pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=True,
        connect_timeout=connect_timeout,
        read_timeout=io_timeout,
        write_timeout=io_timeout,
    )


def connect_local() -> Connection:
    global _local
    _local = _connect(
        LOCAL_DB_HOST,
        LOCAL_DB_PORT,
        LOCAL_DB_USER,
        LOCAL_DB_PASSWORD,
        LOCAL_DB_NAME,
    )
    log.info("MariaDB local connecté (%s/%s)", LOCAL_DB_HOST, LOCAL_DB_NAME)
    return _local


def connect_rds() -> Connection | None:
    """Connexion RDS best-effort : jamais bloquer le local plus d'une seconde."""
    global _rds
    if not rds_configured():
        log.info("RDS non configuré — écriture cloud ignorée.")
        _rds = None
        return None
    box: list[Connection | BaseException] = []

    def _try() -> None:
        try:
            box.append(
                _connect(
                    RDS_HOST,
                    RDS_PORT,
                    RDS_USER,
                    RDS_PASSWORD,
                    RDS_NAME,
                    connect_timeout=1,
                    io_timeout=2,
                )
            )
        except BaseException as exc:
            box.append(exc)

    worker = threading.Thread(target=_try, daemon=True)
    worker.start()
    worker.join(1.5)
    if worker.is_alive() or not box:
        log.warning("RDS timeout — on continue en local.")
        _rds = None
        return None
    result = box[0]
    if isinstance(result, BaseException):
        log.warning("RDS indisponible (%s) — on continue en local.", result)
        _rds = None
        return None
    _rds = result
    log.info("RDS connecté (%s/%s)", RDS_HOST, RDS_NAME)
    return _rds


def _ensure_local() -> Connection:
    global _local
    try:
        if _local is None:
            return connect_local()
        _local.ping(reconnect=True)
        return _local
    except Exception:
        return connect_local()


def _ensure_rds() -> Connection | None:
    global _rds
    if not rds_configured():
        return None
    try:
        if _rds is None:
            return connect_rds()
        _rds.ping(reconnect=True)
        return _rds
    except Exception as exc:
        log.warning("RDS ping/reconnect échoué (%s).", exc)
        return connect_rds()


def _execute_local(sql: str, args: tuple[Any, ...] = ()) -> None:
    conn = _ensure_local()
    with conn.cursor() as cur:
        cur.execute(sql, args)


def _execute_rds(sql: str, args: tuple[Any, ...] = ()) -> None:
    if not rds_configured():
        return

    def _run() -> None:
        try:
            conn = _ensure_rds()
            if conn is None:
                return
            with conn.cursor() as cur:
                cur.execute(sql, args)
        except Exception as exc:
            log.warning("Écriture RDS ignorée: %s", exc)
            global _rds
            _rds = None

    threading.Thread(target=_run, daemon=True).start()


def _query_local(sql: str, args: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    conn = _ensure_local()
    with conn.cursor() as cur:
        cur.execute(sql, args)
        rows = cur.fetchall()
    return list(rows or [])


def insert_mesure(
    plante_id: int,
    temperature: float,
    humidity: float,
    datee: datetime | None = None,
) -> None:
    """Écrit la mesure en local d'abord, puis les mêmes champs sur RDS (id peut différer)."""
    when = datee or datetime.now()
    sql = (
        "INSERT INTO mesures (plante_id, datee, humidity, temperature) "
        "VALUES (%s, %s, %s, %s)"
    )
    args = (plante_id, when, humidity, temperature)
    _execute_local(sql, args)
    _execute_rds(sql, args)


def insert_alerte(
    plante_id: int,
    type_: str,
    message: str,
    valeur: float,
    datee: datetime | None = None,
) -> None:
    when = datee or datetime.now()
    sql = (
        "INSERT INTO alertes (plante_id, datee, `type`, message, valeur) "
        "VALUES (%s, %s, %s, %s, %s)"
    )
    args = (plante_id, when, type_, message, valeur)
    _execute_local(sql, args)
    _execute_rds(sql, args)


def insert_predictions(
    predictions: list[dict[str, Any]],
    plante_id: int | None = None,
) -> None:
    """Remplace le dernier lot de prévisions (1h…6h) en local puis RDS."""
    if not predictions:
        return
    pid = plante_id if plante_id is not None else int(predictions[0].get("plante_id", PLANT_ID))
    generated_at = datetime.now()
    sql_del = "DELETE FROM predictions WHERE plante_id = %s"
    sql_ins = (
        "INSERT INTO predictions "
        "(plante_id, generated_at, horizon_hours, temperature, humidity) "
        "VALUES (%s, %s, %s, %s, %s)"
    )
    _execute_local(sql_del, (pid,))
    for row in predictions:
        args = (
            pid,
            generated_at,
            int(row["horizon_hours"]),
            float(row["temperature"]),
            float(row["humidity"]),
        )
        _execute_local(sql_ins, args)
    _execute_rds(sql_del, (pid,))
    for row in predictions:
        args = (
            pid,
            generated_at,
            int(row["horizon_hours"]),
            float(row["temperature"]),
            float(row["humidity"]),
        )
        _execute_rds(sql_ins, args)


def last_alerte_datetime(plante_id: int, type_: str) -> datetime | None:
    rows = _query_local(
        "SELECT datee FROM alertes WHERE plante_id = %s AND `type` = %s "
        "ORDER BY datee DESC LIMIT 1",
        (plante_id, type_),
    )
    if not rows:
        return None
    value = rows[0].get("datee")
    return value if isinstance(value, datetime) else None


def fetch_latest_prediction_1h(plante_id: int) -> float | None:
    rows = _query_local(
        "SELECT temperature FROM predictions "
        "WHERE plante_id = %s AND horizon_hours = 1 "
        "ORDER BY generated_at DESC LIMIT 1",
        (plante_id,),
    )
    if not rows or rows[0].get("temperature") is None:
        return None
    return float(rows[0]["temperature"])


def last_mesure(plante_id: int) -> dict[str, Any] | None:
    rows = _query_local(
        "SELECT temperature, humidity, datee FROM mesures "
        "WHERE plante_id = %s ORDER BY datee DESC, id DESC LIMIT 1",
        (plante_id,),
    )
    return rows[0] if rows else None


def list_plante_ids() -> list[int]:
    rows = _query_local("SELECT id FROM plantes ORDER BY id ASC")
    return [int(r["id"]) for r in rows]


def photo_exists_today(plante_id: int, jour=None) -> bool:
    from datetime import date as date_cls

    day = jour or date_cls.today()
    rows = _query_local(
        "SELECT id FROM photos WHERE plante_id = %s AND jour = %s LIMIT 1",
        (plante_id, day),
    )
    return bool(rows)


def insert_photo(
    plante_id: int,
    jpeg: bytes,
    temperature: float | None,
    humidity: float | None,
    datee: datetime | None = None,
) -> None:
    """One JPEG per plant per day in local MariaDB (not RDS — blob trop lourd)."""
    when = datee or datetime.now()
    jour = when.date()
    sql = (
        "INSERT INTO photos (plante_id, datee, jour, image_jpeg, temperature, humidity) "
        "VALUES (%s, %s, %s, %s, %s, %s) "
        "ON DUPLICATE KEY UPDATE datee=VALUES(datee), image_jpeg=VALUES(image_jpeg), "
        "temperature=VALUES(temperature), humidity=VALUES(humidity)"
    )
    _execute_local(sql, (plante_id, when, jour, jpeg, temperature, humidity))


def insert_vision(
    plante_id: int,
    label: str,
    status: str,
    confidence: float | None,
    datee: datetime | None = None,
) -> None:
    when = datee or datetime.now()
    sql = (
        "INSERT INTO vision (plante_id, datee, label, status, confidence) "
        "VALUES (%s, %s, %s, %s, %s)"
    )
    args = (plante_id, when, label, status, confidence)
    _execute_local(sql, args)
    _execute_rds(sql, args)


def fetch_recent_mesures(plante_id: int, limit: int = 400) -> list[dict[str, Any]]:
    rows = _query_local(
        "SELECT datee, temperature, humidity FROM mesures "
        "WHERE plante_id = %s ORDER BY datee DESC LIMIT %s",
        (plante_id, limit),
    )
    rows.reverse()
    return rows


def close() -> None:
    global _local, _rds
    for conn in (_local, _rds):
        if conn is None:
            continue
        try:
            conn.close()
        except Exception:
            pass
    _local = None
    _rds = None
