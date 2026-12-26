#!/usr/bin/env bash
# =============================================================================
# Installation idempotente — Raspberry Pi OS (Pi 5)
# Plant Growth Monitoring — ENSA Berrechid
#
# Usage (depuis le dépôt, sur le Pi) :
#   chmod +x scripts/install_pi.sh scripts/start_pi.sh
#   ./scripts/install_pi.sh
#
# Le script :
#   - installe les paquets apt (Python, GPIO, I2C, MariaDB, webcam)
#   - active I2C
#   - crée le venv $HOME/iot-env
#   - pip install backend/ pi/ ml/ requirements.txt
#   - importe database/schema.sql (+ vues Power BI en local)
#   - installe les units systemd plant-monitor-*.service
# =============================================================================
set -euo pipefail

if [[ -t 1 ]]; then
  log()  { printf '\033[1;32m[install]\033[0m %s\n' "$*"; }
  warn() { printf '\033[1;33m[attention]\033[0m %s\n' "$*"; }
else
  log()  { printf '[install] %s\n' "$*"; }
  warn() { printf '[attention] %s\n' "$*"; }
fi

if [[ "$(id -u)" -eq 0 ]]; then
  echo "Ne pas lancer en root. Utiliser l'utilisateur du Pi (ex. pi), sudo sera appelé au besoin."
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
IOT_USER="$(id -un)"
IOT_HOME="${HOME}"
VENV_DIR="${IOT_HOME}/iot-env"
# Alias historique demandé : /home/pi/iot-env si on est bien l'utilisateur pi
if [[ "${IOT_HOME}" == "/home/pi" ]]; then
  VENV_DIR="/home/pi/iot-env"
fi

export DEBIAN_FRONTEND=noninteractive

log "Projet     : ${PROJECT_ROOT}"
log "Utilisateur: ${IOT_USER}"
log "Venv       : ${VENV_DIR}"

# ---------------------------------------------------------------------------
# Paquets système
# ---------------------------------------------------------------------------
log "Mise à jour apt…"
sudo apt-get update -y

# Webcam USB → v4l-utils (pas libcamera-apps, réservé au module CSI)
# OpenCV pip a besoin des libs image / atlas
log "Installation des paquets…"
sudo apt-get install -y \
  python3 \
  python3-venv \
  python3-pip \
  python3-dev \
  python3-lgpio \
  build-essential \
  pkg-config \
  git \
  libgpiod2 \
  libgpiod-dev \
  python3-libgpiod \
  i2c-tools \
  mariadb-server \
  mariadb-client \
  ffmpeg \
  v4l-utils \
  libatlas3-base \
  libopenjp2-7 \
  libtiff6 \
  libjpeg-dev \
  zlib1g-dev \
  libgl1 \
  libglib2.0-0 \
  libsm6 \
  libxext6 \
  libxrender1 \
  libavcodec-dev \
  libavformat-dev \
  libswscale-dev \
  default-libmysqlclient-dev \
  libmariadb-dev

# libtiff5 existe encore sur Bookworm ? on ignore l'échec
sudo apt-get install -y libtiff5 2>/dev/null || true

if sudo apt-get install -y ustreamer; then
  log "ustreamer installé."
else
  warn "Paquet ustreamer absent d'apt. L'installer à la main, puis : sudo systemctl start plant-monitor-ustreamer"
fi

# ---------------------------------------------------------------------------
# I2C (LCD PCF8574 sur GPIO2/GPIO3, bus 1)
# raspi-config nonint : 0 = enable
# ---------------------------------------------------------------------------
log "Activation I2C…"
if command -v raspi-config >/dev/null 2>&1; then
  sudo raspi-config nonint do_i2c 0
fi

BOOT_CFG=""
if [[ -f /boot/firmware/config.txt ]]; then
  BOOT_CFG="/boot/firmware/config.txt"
elif [[ -f /boot/config.txt ]]; then
  BOOT_CFG="/boot/config.txt"
fi
if [[ -n "${BOOT_CFG}" ]] && ! sudo grep -qE '^dtparam=i2c_arm=on' "${BOOT_CFG}"; then
  echo "dtparam=i2c_arm=on" | sudo tee -a "${BOOT_CFG}" >/dev/null
  log "dtparam=i2c_arm=on ajouté dans ${BOOT_CFG} (reboot recommandé)"
fi

if [[ -f /etc/modules ]] && ! grep -qE '^i2c-dev' /etc/modules; then
  echo "i2c-dev" | sudo tee -a /etc/modules >/dev/null
fi

sudo modprobe i2c-dev 2>/dev/null || true

sudo usermod -aG i2c,gpio,video,dialout "${IOT_USER}" || true
log "Utilisateur ${IOT_USER} ajouté aux groupes i2c, gpio, video, dialout (reconnecter le SSH si GPIO refuse l'accès)."

# ---------------------------------------------------------------------------
# Fichier .env
# ---------------------------------------------------------------------------
if [[ ! -f "${PROJECT_ROOT}/.env" ]]; then
  if [[ -f "${PROJECT_ROOT}/.env.example" ]]; then
    cp "${PROJECT_ROOT}/.env.example" "${PROJECT_ROOT}/.env"
    log ".env créé depuis .env.example — remplir RDS_HOST / RDS_USER / RDS_PASSWORD (jamais committer)."
  else
    warn ".env.example introuvable. Créer ${PROJECT_ROOT}/.env à la main."
  fi
else
  log ".env déjà présent, conservé."
fi

# ---------------------------------------------------------------------------
# Environnement virtuel Python
# ---------------------------------------------------------------------------
log "Venv Python…"
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
fi
# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"
python -m pip install --upgrade pip wheel setuptools

install_req() {
  local f="$1"
  if [[ -f "${PROJECT_ROOT}/${f}" ]]; then
    log "pip install -r ${f}"
    pip install -r "${PROJECT_ROOT}/${f}"
  else
    warn "${f} introuvable — ignoré (le camarade backend/pi/ml ne l'a peut-être pas encore poussé)."
  fi
}

install_req "backend/requirements.txt"
install_req "pi/requirements.txt"
install_req "ml/requirements.txt"

# ---------------------------------------------------------------------------
# MariaDB + schéma
# ---------------------------------------------------------------------------
log "Démarrage MariaDB…"
sudo systemctl enable mariadb
sudo systemctl start mariadb

# Attendre que le socket accepte les connexions
for _ in $(seq 1 20); do
  if sudo mariadb -e "SELECT 1" >/dev/null 2>&1 || sudo mysql -e "SELECT 1" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

MARIADB_BIN="mariadb"
if ! command -v mariadb >/dev/null 2>&1; then
  MARIADB_BIN="mysql"
fi

log "Import database/schema.sql (base iot_db, user iot)…"
sudo "${MARIADB_BIN}" < "${PROJECT_ROOT}/database/schema.sql"
# Le CREATE USER du schéma est destiné au Pi. On le rejoue ici (IF NOT EXISTS)
# pour rester idempotent même si une partie du fichier a été commentée.
sudo "${MARIADB_BIN}" <<'EOSQL'
CREATE USER IF NOT EXISTS 'iot'@'%' IDENTIFIED BY 'Iot#2026';
CREATE USER IF NOT EXISTS 'iot'@'localhost' IDENTIFIED BY 'Iot#2026';
GRANT ALL PRIVILEGES ON iot_db.* TO 'iot'@'%';
GRANT ALL PRIVILEGES ON iot_db.* TO 'iot'@'localhost';
FLUSH PRIVILEGES;
EOSQL

if [[ -f "${PROJECT_ROOT}/database/migrate_photos_vision.sql" ]]; then
  log "Tables photos + vision…"
  sudo "${MARIADB_BIN}" < "${PROJECT_ROOT}/database/migrate_photos_vision.sql"
fi

if [[ -f "${PROJECT_ROOT}/database/views_powerbi.sql" ]]; then
  log "Import des vues Power BI en local (copie, la prod Power BI lit RDS)…"
  sudo "${MARIADB_BIN}" iot_db < "${PROJECT_ROOT}/database/views_powerbi.sql"
fi

# Vérification rapide du compte TP
if "${MARIADB_BIN}" -u iot -p'Iot#2026' -h 127.0.0.1 iot_db -e "SELECT id, nom FROM plantes;" >/dev/null 2>&1; then
  log "Connexion iot@iot_db OK."
else
  warn "La connexion iot / Iot#2026 a échoué. Recréation du compte…"
  sudo "${MARIADB_BIN}" <<'EOSQL'
CREATE DATABASE IF NOT EXISTS iot_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'iot'@'%' IDENTIFIED BY 'Iot#2026';
CREATE USER IF NOT EXISTS 'iot'@'localhost' IDENTIFIED BY 'Iot#2026';
GRANT ALL PRIVILEGES ON iot_db.* TO 'iot'@'%';
GRANT ALL PRIVILEGES ON iot_db.* TO 'iot'@'localhost';
FLUSH PRIVILEGES;
EOSQL
fi

# ---------------------------------------------------------------------------
# Point d'entrée uvicorn (package backend.app.main)
# ---------------------------------------------------------------------------
UVICORN_APP="backend.app.main:app"
if [[ -f "${PROJECT_ROOT}/backend/app/main.py" ]]; then
  UVICORN_APP="backend.app.main:app"
elif [[ -f "${PROJECT_ROOT}/backend/main.py" ]]; then
  UVICORN_APP="backend.main:app"
elif [[ -f "${PROJECT_ROOT}/backend/app.py" ]]; then
  UVICORN_APP="backend.app:app"
else
  warn "backend/app/main.py introuvable — unit API générée avec backend.app.main:app"
fi

# ---------------------------------------------------------------------------
# Units systemd (placeholders remplacés)
# ---------------------------------------------------------------------------
log "Installation des services systemd…"
render_unit() {
  local src="$1"
  local dest="$2"
  sed \
    -e "s|__IOT_USER__|${IOT_USER}|g" \
    -e "s|__PROJECT_ROOT__|${PROJECT_ROOT}|g" \
    -e "s|__VENV_DIR__|${VENV_DIR}|g" \
    -e "s|__UVICORN_APP__|${UVICORN_APP}|g" \
    "${src}" | sudo tee "${dest}" >/dev/null
}

render_unit "${SCRIPT_DIR}/plant-monitor-acquisition.service" \
  /etc/systemd/system/plant-monitor-acquisition.service
render_unit "${SCRIPT_DIR}/plant-monitor-api.service" \
  /etc/systemd/system/plant-monitor-api.service
render_unit "${SCRIPT_DIR}/plant-monitor-ustreamer.service" \
  /etc/systemd/system/plant-monitor-ustreamer.service
render_unit "${SCRIPT_DIR}/plant-monitor-vision.service" \
  /etc/systemd/system/plant-monitor-vision.service

sudo systemctl daemon-reload
sudo systemctl enable \
  plant-monitor-acquisition.service \
  plant-monitor-api.service \
  plant-monitor-ustreamer.service \
  plant-monitor-vision.service

if [[ ! -f "${PROJECT_ROOT}/frontend/dist/index.html" ]]; then
  warn "frontend/dist absent. Sur le PC portable : cd frontend && npm install && npm run build — puis recopier frontend/dist sur le Pi."
fi
if [[ ! -f "${PROJECT_ROOT}/ml/models/modele_temp.joblib" ]]; then
  warn "Modèle absent. Lancer : source ${VENV_DIR}/bin/activate && python ml/train.py"
fi

log "Services activés (start : plant-monitor-acquisition plant-monitor-api plant-monitor-ustreamer plant-monitor-vision)"
log "Logs     : journalctl -u plant-monitor-api -f""

# ---------------------------------------------------------------------------
# Contrôles matériels non bloquants
# ---------------------------------------------------------------------------
if command -v i2cdetect >/dev/null 2>&1; then
  log "Scan I2C bus 1 (LCD attendu à 0x27) :"
  sudo i2cdetect -y 1 || warn "i2cdetect a échoué — câbler le LCD et rebooter si I2C vient d'être activé."
fi
if [[ -e /dev/video0 ]]; then
  log "Webcam USB détectée : /dev/video0"
else
  warn "Pas de /dev/video0 — brancher la webcam USB."
fi

echo
log "Terminé."
echo "  1. Compléter ${PROJECT_ROOT}/.env (RDS_* depuis .env.example, jamais en dur dans git)."
echo "  2. Entraîner le modèle : source ${VENV_DIR}/bin/activate && python ml/train.py"
echo "  3. Copier plant_model.tflite dans ml/models/ (labels.txt est déjà là)"
echo "  4. Démarrer : sudo systemctl start plant-monitor-acquisition plant-monitor-api plant-monitor-ustreamer plant-monitor-vision"
echo "  5. Dashboard : http://$(hostname -I 2>/dev/null | awk '{print $1}'):8000"
echo "  6. Reboot conseillé si I2C vient d'être activé : sudo reboot"
