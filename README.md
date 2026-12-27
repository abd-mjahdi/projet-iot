# Plant Growth Monitoring

IoT system that monitors an indoor plant: temperature and humidity, LCD display, USB camera, web dashboard, 1–6 hour forecasts, and Power BI reports.

Live sensor values come from a **DHT11**. The forecast model is trained on the public [UCI Occupancy Detection](https://archive.ics.uci.edu/dataset/357/occupancy+detection) dataset (indoor temperature and humidity). The dashboard has no login. The UI is in French.

## Hardware (Raspberry Pi 5)

| Device | Connection |
|--------|------------|
| DHT11 DATA | GPIO4 (pin 7) |
| DHT11 VCC / GND | 3.3 V (pin 1) / GND (pin 6) |
| LCD 16×2 I2C SDA / SCL | GPIO2 / GPIO3 (pins 3 and 5) |
| LCD VCC / GND | 5 V / GND |
| LED | GPIO17 (pin 11) with a 220–330 Ω resistor |
| Buzzer | GPIO27 (pin 13) |
| USB webcam | `/dev/video0` |

Wiring details: [`docs/CABLAGE.md`](docs/CABLAGE.md).

Comfort range: **18–26 °C** and **40–60 %** humidity. Out of range: LED blinks, short beep, row in `alertes`.

## Architecture

```mermaid
flowchart LR
  DHT11[DHT11] --> ACQ[acquisition.py]
  CAM[USB camera] --> US[ustreamer]
  ACQ --> LCD[LCD]
  ACQ --> LED[LED]
  ACQ --> BZ[Buzzer]
  ACQ --> MDB[(MariaDB local)]
  ACQ --> RDS[(AWS RDS)]
  API[FastAPI :8000] --> MDB
  US --> API
  UI[Dashboard] --> API
  PBI[Power BI] --> RDS
```

- **MariaDB on the Pi** (`iot_db`) is the source of truth for the website.
- **AWS RDS MySQL** is a copy for Power BI. If RDS is unreachable, the Pi keeps writing locally.

Default local database: user `iot`, password `Iot#2026`, database `iot_db`. RDS credentials go only in `.env` (copy from `.env.example`).

## Install on the Raspberry Pi

Raspberry Pi OS. Work on the Pi (SSH is fine).

```bash
git clone https://github.com/abd-mjahdi/projet-iot.git
cd projet-iot
cp .env.example .env
```

Edit `.env` and set `RDS_HOST`, `RDS_USER`, `RDS_PASSWORD`, and `RDS_NAME` if you use Power BI. Leave the local MariaDB lines as they are.

```bash
chmod +x scripts/install_pi.sh scripts/start_pi.sh
./scripts/install_pi.sh
sudo reboot
```

After reboot:

```bash
cd ~/projet-iot
sudo i2cdetect -y 1
```

`27` is the usual LCD address. If you see `3f`, set `LCD_I2C_ADDRESS=0x3F` in `.env`.

Optional vision model: place `plant_model.tflite` in `ml/models/` next to `labels.txt`.

```bash
sudo systemctl start plant-monitor-acquisition plant-monitor-api plant-monitor-ustreamer plant-monitor-vision
hostname -I
```

Open `http://PI_IP:8000` on the same network. API health: `http://PI_IP:8000/api/health`.

Without systemd, `./scripts/start_pi.sh` starts the API. Start acquisition in another terminal:

```bash
source "$HOME/iot-env/bin/activate"
python pi/acquisition.py
```

## Train the forecast model

```bash
source "$HOME/iot-env/bin/activate"
python ml/train.py
```

This writes `ml/models/modele_temp.joblib`, `ml/models/modele_hum.joblib`, and `ml/models/meta.json`. The API reports `trained_on` from that metadata.

## Power BI

Connect Power BI Desktop to **RDS only** (not the Pi). Steps: [`powerbi/GUIDE.md`](powerbi/GUIDE.md). DAX measures: [`powerbi/dax_mesures.txt`](powerbi/dax_mesures.txt).

On RDS, import `database/schema.sql` **without** the `CREATE USER` block at the end, then `database/views_powerbi.sql`. Do not commit `.env` or `.pbix` files.

## Configuration

| Variable | Role |
|----------|------|
| `LOCAL_DB_*` | Local MariaDB (`localhost`, `iot`, `Iot#2026`, `iot_db`) |
| `RDS_*` | Cloud MySQL for Power BI |
| `GPIO_DHT` / `GPIO_LED` / `GPIO_BUZZER` | 4 / 17 / 27 |
| `LCD_I2C_ADDRESS` | `0x27` |
| `TEMP_MIN` / `TEMP_MAX` | 18 / 26 |
| `HUM_MIN` / `HUM_MAX` | 40 / 60 |
| `SAMPLE_INTERVAL_SEC` | 30 |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8000` |

## API

FastAPI on port **8000**. JSON is snake_case. Full list: [`docs/CONTRACT.md`](docs/CONTRACT.md).

| Method | Path |
|--------|------|
| GET | `/api/health` |
| GET | `/api/plants` |
| GET | `/api/plants/1` |
| GET | `/api/plants/1/current` |
| GET | `/api/plants/1/mesures?hours=24` |
| GET | `/api/plants/1/predictions` |
| GET | `/api/plants/1/stats` |
| GET | `/api/plants/1/alerts` |
| GET | `/stream` live camera |

## Troubleshooting

| Problem | Check |
|---------|--------|
| Site does not open | `journalctl -u plant-monitor-api -f` |
| No temperature / blank LCD | `journalctl -u plant-monitor-acquisition -f` |
| `i2cdetect` empty | Enable I2C, check SDA/SCL, LCD 5 V |
| LCD at `0x3F` | `LCD_I2C_ADDRESS=0x3F` in `.env` |
| DHT timeout | 10 kΩ pull-up, 3.3 V, short cable |
| LED always off | Resistor and polarity on GPIO17 |
| No camera | `ls -l /dev/video0` |
| Empty charts | Acquisition service not running |
| RDS timeout, site still works | Expected offline: the site uses local MariaDB |
