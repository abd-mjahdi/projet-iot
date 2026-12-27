# Contrat HTTP et données

FastAPI sert l'interface depuis `frontend/dist` et expose les routes ci-dessous sans authentification. En local, consulter `http://IP_DU_PI:8000/docs` pour explorer les paramètres. Les exemples utilisent la plante 1. Remplacer `{plant_id}` par un identifiant entier.

## État des services

`GET /api/health` exécute un test SQL local. Exemple avec MariaDB joignable :

```json
{"ok":true,"db_local":true,"db_rds":false,"camera":null}
```

Les champs `ok` et `db_local` suivent le même test. [La route](../backend/app/routers/health.py) fixe toujours `db_rds` à false et `camera` à null. Contrôler séparément les images et la fraîcheur des mesures.

## Plantes et mesures

| Méthode | Chemin | Réponse |
|---|---|---|
| GET | `/api/plants` | Liste des plantes avec dernière mesure, indicateurs de plage et score. |
| GET | `/api/plants/{plant_id}` | Détail avec dernière analyse visuelle dans `vision` si disponible. |
| GET | `/api/plants/{plant_id}/current` | Dernière mesure et score. En l'absence de relevés, les champs valent null. |
| GET | `/api/plants/{plant_id}/mesures?hours=24` | Relevés du plus ancien au plus récent. Fenêtre de 1 à 744 h. |
| GET | `/api/plants/{plant_id}/stats?hours=24` | Nombre, moyennes, extrêmes, part conforme et nombre d'alertes sur la fenêtre de 1 à 744 h. |
| GET | `/api/plants/{plant_id}/alerts?limit=50` | Alertes récentes, ordre décroissant, limite de 1 à 500. Types `temperature` et `humidity`. |
| GET | `/api/plants/{plant_id}/predictions` | `trained_on`, `generated_at` et liste `points` avec `horizon_hours`, `temperature` et `humidity`. |

Exemple fictif de `GET /api/plants/1/current` avec les seuils par défaut :

```json
{
  "temperature": 27.0, "humidity": 50.0, "datee": "2026-01-12T14:00:00",
  "in_range_temp": false, "in_range_hum": true, "in_range": false,
  "comfort_score": 85
}
```

- `datee` reprend le nom SQL. Les horodatages locaux sont fournis sans décalage de fuseau.
- Le score part de 100 et perd 15 points par degré hors plage et 2 par point d'humidité hors plage. Le résultat est borné entre 0 et 100 et arrondi.
- `pct_time_in_range` compte le pourcentage de **relevés** conformes sur les deux critères, sans pondération temporelle. Malgré son nom, `alerts_24h` utilise la fenêtre `hours` demandée.
- Les routes de liste, détail et mesure courante peuvent créer la plante 1 si la table est vide. Les routes exigeant une plante existante renvoient 404 si elle demeure introuvable.
- L'API lit le lot de prévisions le plus récent des 15 dernières minutes. À défaut, elle tente un calcul sur les 400 derniers relevés au maximum et enregistre les points localement. Une liste vide peut signaler un historique ou un modèle indisponible.

## Caméra, vision et galerie

| Méthode | Chemin | Réponse |
|---|---|---|
| GET | `/stream` | Flux MJPEG relayé par FastAPI depuis uStreamer. |
| GET | `/api/camera/status` | `ok`, `stream_url`, `ustreamer`. Le test vérifie la réception d'une capture. |
| GET | `/api/camera/{plant_id}/snapshot` | Capture JPEG de la caméra commune. L'identifiant ne sélectionne aucune caméra et ne déclenche aucune recherche en base. |
| GET | `/api/plants/{plant_id}/vision` | Dernier résultat avec `label`, `status`, `confidence`, `datee`, `healthy`. Ces champs valent null avant la première analyse. |
| POST | `/api/plants/{plant_id}/vision/predict` | Capture, classification immédiate et insertion dans la table locale `vision`. Cette action ne crée pas de photo dans la galerie. |
| GET | `/api/plants/{plant_id}/photos?limit=30` | Métadonnées et URL des images par jour décroissant. Limite de 1 à 365. |
| GET | `/api/plants/{plant_id}/photos/{photo_id}/image` | JPEG de la photo associée à la plante ou 404. |

Une caméra inaccessible peut entraîner une réponse 503 pour le flux, la capture ou l'analyse immédiate. Un échec du modèle lors du POST donne également 503. Les paramètres numériques hors limites donnent 422.

Sources : [routes plantes](../backend/app/routers/plants.py), [caméra](../backend/app/routers/camera.py), [application](../backend/app/main.py), [schéma SQL](../database/schema.sql).
