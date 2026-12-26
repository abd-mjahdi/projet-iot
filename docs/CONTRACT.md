# Contrat API / BDD — Plant Growth Monitoring

Tout le monde s’aligne sur ce fichier. Pas d’auth. UI en français.

## Deux bases

- **MariaDB local** (`iot_db`) : source de vérité du dashboard. Le frontend ne parle qu’au backend local.
- **AWS RDS MySQL** : copie des mesures pour Power BI + backup cloud. Le backend et `acquisition.py` écrivent ici (best-effort si internet down).

## GPIO (BCM)

| Composant | Pin |
|-----------|-----|
| DHT11 DATA | GPIO4 |
| LCD I2C SDA/SCL | GPIO2 / GPIO3 |
| LED (simple, blink hors plage) | GPIO17 |
| Buzzer (bip entrée hors plage) | GPIO27 |
| LCD I2C | 0x27, 16x2 PCF8574 |

## Plages plante d’intérieur

- Température OK : 18–26 °C
- Humidité OK : 40–60 %

## Tables (local + RDS, même schéma)

Voir `database/schema.sql`. Table imposée TP : `mesures(id, datee, humidity, temperature)` + `plante_id`.

## API FastAPI `http://PI_IP:8000`

JSON camelCase côté front via alias, **snake_case** dans l’API Python.

### `GET /api/health`
```json
{ "ok": true, "db_local": true, "db_rds": true, "camera": true }
```

### `GET /api/plants`
```json
[{ "id": 1, "nom": "Plante du salon", "espece": "Plante d'intérieur", "lieu": "Salon" }]
```

### `GET /api/plants/1`
Objet plante + `current`, `in_range`, `comfort_score` (0–100).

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
Prévisions 1h…6h (modèle sklearn, dataset public UCI Occupancy — dit dans le README).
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

### `GET /api/camera/1`
MJPEG `multipart/x-mixed-replace` webcam USB `/dev/video0`.

Frontend Vite proxy `/api` → `http://127.0.0.1:8000`.
En prod, FastAPI sert `frontend/dist`.
