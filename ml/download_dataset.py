"""Télécharge le jeu public UCI Occupancy Detection (pas le DHT11)."""

from __future__ import annotations

import logging
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
RAW_DIR = ML_DIR / "data" / "raw"
ZIP_PATH = ML_DIR / "data" / "occupancy_data.zip"

UCI_URLS = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/00357/occupancy_data.zip",
    "https://archive.ics.uci.edu/static/public/357/occupancy+detection.zip",
)

log = logging.getLogger(__name__)


def download_and_extract(dest_raw: Path | None = None) -> Path:
    """Télécharge le zip UCI et extrait vers ml/data/raw/. Lève si le réseau échoue."""
    raw_dir = dest_raw or RAW_DIR
    raw_dir.mkdir(parents=True, exist_ok=True)
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)

    existing = _occupancy_files(raw_dir)
    if existing:
        log.info("Dataset déjà présent (%s fichiers) dans %s", len(existing), raw_dir)
        return raw_dir

    last_error: BaseException | None = None
    downloaded = False
    for url in UCI_URLS:
        log.info("Téléchargement %s", url)
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "plant-growth-monitor/1.0 (student project)"},
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
            if len(data) < 1000:
                raise RuntimeError(f"Réponse trop petite ({len(data)} octets) depuis {url}")
            ZIP_PATH.write_bytes(data)
            downloaded = True
            log.info("Zip enregistré (%s octets) → %s", len(data), ZIP_PATH)
            break
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
            last_error = exc
            log.warning("Échec %s: %s", url, exc)

    if not downloaded:
        raise RuntimeError(
            "Impossible de télécharger Occupancy Detection (UCI). "
            f"Dernière erreur: {last_error}"
        ) from last_error

    with zipfile.ZipFile(ZIP_PATH) as archive:
        archive.extractall(raw_dir)

    # Aplatir un éventuel sous-dossier unique.
    members = [p for p in raw_dir.iterdir() if p.name != "__MACOSX"]
    if len(members) == 1 and members[0].is_dir():
        nested = members[0]
        for child in nested.iterdir():
            target = raw_dir / child.name
            if not target.exists():
                child.replace(target)
        try:
            nested.rmdir()
        except OSError:
            pass

    files = _occupancy_files(raw_dir)
    if not files:
        raise RuntimeError(
            f"Zip extrait mais aucun fichier occupancy (datatraining.txt, …) dans {raw_dir}"
        )
    log.info("Extrait: %s", ", ".join(p.name for p in files))
    return raw_dir


def _occupancy_files(raw_dir: Path) -> list[Path]:
    names = ("datatraining.txt", "datatest.txt", "datatest2.txt")
    found: list[Path] = []
    for path in raw_dir.rglob("*"):
        if path.is_file() and path.name.lower() in names:
            found.append(path)
        elif path.is_file() and path.suffix.lower() in {".txt", ".csv"}:
            found.append(path)
    # Préférer les noms UCI canoniques s'ils existent, sinon tous les txt/csv.
    canonical = [p for p in found if p.name.lower() in names]
    return canonical or found


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    try:
        path = download_and_extract()
        print(f"OK — fichiers dans {path}")
        return 0
    except Exception as exc:
        print(f"ERREUR téléchargement UCI: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
