# API and database

No authentication. Dashboard UI in French.

## Databases

- **Local MariaDB** (`iot_db`): source of truth for the website.
- **AWS RDS MySQL**: copy of the same schema for Power BI. Writes are best-effort if the network is down.

Schema: `database/schema.sql`. Main table: `mesures(id, plante_id, datee, humidity, temperature)`. The column name `datee` is intentional.

## GPIO (BCM)

| Device | Pin |
|--------|-----|
| DHT11 DATA | GPIO4 |
| LCD I2C SDA / SCL | GPIO2 / GPIO3 |
| LED | GPIO17 |
| Buzzer | GPIO27 |
| LCD I2C address | 0x27 (16×2 PCF8574) |

## Comfort range

- Temperature: 18–26 °C
- Humidity: 40–60 %

## HTTP API (`http://PI_IP:8000`)

### `GET /api/health`

```json
{ "ok": true, "db_local": true, "db_rds": true, "camera": true }
```

### `GET /api/plants`

```json
[{ "id": 1, "nom": "Plante du salon", "espece": "Plante d'intérieur", "lieu": "Salon" }]
```

### `GET /api/plants/1`

Plant object plus `current`, `in_range`, and `comfort_score` (0–100).

### `GET /api/plants/1/current`

```json
{
  "temperature": 22.4,
  "humidity": 48.0,
  "datee": "2026-12-26T20:00:00",
  "in_range_temp": true,
  "in_range_hum": true,
  "in_range": true
}
```

### `GET /api/plants/1/mesures?hours=24`

```json
[{ "id": 1, "datee": "...", "temperature": 22.1, "humidity": 47.5 }]
```

### `GET /api/plants/1/predictions`

Forecasts for 1–6 hours (scikit-learn, UCI Occupancy Detection).

```json
{
  "trained_on": "UCI Occupancy Detection (public)",
  "generated_at": "...",
  "points": [
    { "horizon_hours": 1, "temperature": 22.8, "humidity": 49.1 }
  ]
}
```

### `GET /api/plants/1/stats`

```json
{
  "count": 120,
  "temp_avg": 22.1, "temp_min": 19.0, "temp_max": 25.2,
  "hum_avg": 47.0, "hum_min": 38.0, "hum_max": 61.0,
  "pct_time_in_range": 86.5,
  "alerts_24h": 3
}
```

### `GET /api/plants/1/alerts?limit=50`

```json
[{ "id": 1, "datee": "...", "type": "temperature", "message": "...", "valeur": 27.1 }]
```

### `GET /stream`

MJPEG live camera.

In development, Vite proxies `/api` to `http://127.0.0.1:8000`. In production, FastAPI serves `frontend/dist`.
