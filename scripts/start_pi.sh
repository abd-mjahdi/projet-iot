#!/usr/bin/env bash
# =============================================================================
# Démarrage interactif (sans systemd) — API FastAPI
# L'acquisition capteurs est un second processus : systemd ou autre terminal.
#
#   ./scripts/start_pi.sh
#
# Dashboard : http://IP_DU_PI:8000
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
VENV_DIR="${HOME}/iot-env"
if [[ "${HOME}" == "/home/pi" ]]; then
  VENV_DIR="/home/pi/iot-env"
fi

if [[ ! -d "${VENV_DIR}" ]]; then
  echo "Venv introuvable (${VENV_DIR}). Lancer d'abord : ./scripts/install_pi.sh"
  exit 1
fi

# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"
cd "${PROJECT_ROOT}"
export PYTHONPATH="${PROJECT_ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

if [[ -f "${PROJECT_ROOT}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${PROJECT_ROOT}/.env"
  set +a
else
  echo "[attention] Pas de .env — copier .env.example vers .env (RDS facultatif)."
fi

UVICORN_APP="backend.app.main:app"
if [[ -f "${PROJECT_ROOT}/backend/app/main.py" ]]; then
  UVICORN_APP="backend.app.main:app"
elif [[ -f "${PROJECT_ROOT}/backend/main.py" ]]; then
  UVICORN_APP="backend.main:app"
elif [[ -f "${PROJECT_ROOT}/backend/app.py" ]]; then
  UVICORN_APP="backend.app:app"
fi

API_HOST="${API_HOST:-0.0.0.0}"
API_PORT="${API_PORT:-8000}"
IP_LAN="$(hostname -I 2>/dev/null | awk '{print $1}')"
IP_LAN="${IP_LAN:-IP_PI}"

echo "=============================================="
echo "  Plant Monitor — API"
echo "  venv     : ${VENV_DIR}"
echo "  app      : ${UVICORN_APP}"
echo "  dashboard: http://${IP_LAN}:${API_PORT}"
echo "=============================================="
echo
echo "Acquisition DHT11, affichage LCD et alertes en base :"
echo "  • recommandé : sudo systemctl start plant-monitor-acquisition"
echo "  • ou autre terminal : source ${VENV_DIR}/bin/activate"
echo "                        python ${PROJECT_ROOT}/pi/acquisition.py"
echo
echo "Logs API systemd : journalctl -u plant-monitor-api -f"
echo "Ctrl+C arrête uniquement uvicorn (pas l'acquisition systemd)."
echo

exec uvicorn "${UVICORN_APP}" --host "${API_HOST}" --port "${API_PORT}"
