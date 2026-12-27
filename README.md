# Plant Growth Monitoring

Station de suivi du microclimat d'une plante d'intérieur, développée à l'ENSA Berrechid. Un Raspberry Pi 5 collecte la température et l'humidité relative de **l'air**. Le tableau de bord affiche les mesures, les alertes et les prévisions. Une caméra peut compléter le suivi par des images.

Le projet ne mesure directement ni la croissance, ni l'humidité du sol. Il ne commande pas l'arrosage.

## Ce qui fonctionne ensemble

| Fonction | Chemin dans le code | Conditions |
|---|---|---|
| Acquisition | [pi/acquisition.py](pi/acquisition.py) et [pi/hardware.py](pi/hardware.py) | DHT11 accessible via Linux IIO, pilotes Python et MariaDB locale. Une plante désignée par `PLANT_ID`. |
| Consultation | [FastAPI](backend/app/main.py) et [React](frontend/src/pages/Plant.jsx) | L'API sert `frontend/dist` et lit MariaDB. La consultation de l'historique reste possible si l'acquisition s'arrête. |
| Prévisions | [ml/predict.py](ml/predict.py) | Deux modèles fournis pour six échéances de 1 à 6 h. L'acquisition peut continuer sans prévisions. |
| Vidéo et vision | [uStreamer](scripts/plant-monitor-ustreamer.service) et [pi/vision.py](pi/vision.py) | La vidéo nécessite une caméra. L'analyse et la photo quotidienne nécessitent aussi une inférence réussie. |
| Analyse Power BI | [pi/db.py](pi/db.py) et [guide Power BI](powerbi/GUIDE.md) | Copie facultative sur MySQL RDS. Les images JPEG restent locales. |

Le [montage réalisé](docs/CABLAGE.md) associe le DHT11, l'écran LCD et la webcam USB. Les alertes sont consultables dans le tableau de bord.

## Installation sur le Raspberry Pi

1. Depuis un compte utilisateur ordinaire disposant de sudo, préparer le dépôt. Sur une installation existante, conserver le fichier local de configuration.

   ```bash
   git clone https://github.com/abd-mjahdi/projet-iot.git
   cd projet-iot
   test -f .env || cp .env.example .env
   ```

2. [Configurer le DHT11 dans le système](docs/CABLAGE.md) avant le redémarrage. L'installateur active I²C mais ne charge pas le pilote du capteur. Vérifier `LOCAL_DB_*` et `PLANT_ID` dans `.env`. Laisser `RDS_HOST` vide pour un fonctionnement local.
3. Lire [le script d'installation](scripts/install_pi.sh) avant de le lancer. Il installe des paquets, prépare `~/iot-env`, importe le schéma et les vues, configure des comptes MariaDB de démonstration et active quatre services au démarrage. Une réimportation du schéma réécrit les informations de la plante 1. Sauvegarder une base existante. Les identifiants locaux figurent dans le SQL et le script, modifier uniquement `.env` ne les change pas en base.

   ```bash
   bash -n scripts/install_pi.sh && bash scripts/install_pi.sh
   ```

4. Si la station ne dispose pas de caméra, désactiver les deux services associés après l'installation et avant le redémarrage.

   ```bash
   sudo systemctl disable --now plant-monitor-vision plant-monitor-ustreamer
   ```

5. Redémarrer le Pi après une installation réussie. Vérifier les services depuis un terminal sur le Pi.

   ```bash
   systemctl status plant-monitor-acquisition plant-monitor-api --no-pager
   curl -s http://127.0.0.1:8000/api/health
   curl -s http://127.0.0.1:8000/api/plants/1/current
   hostname -I
   ```

Ouvrir `http://IP_DU_PI:8000/` sur le réseau local. Adapter l'identifiant 1 si nécessaire. Vérifier que `datee` avance après un ou deux cycles de 30 s. **Un état de santé positif confirme uniquement la connexion à MariaDB.** Le tableau de bord et le flux ne demandent aucune authentification. Les unités fournies écoutent sur toutes les interfaces aux ports 8000 et 8080. Réserver ces services au réseau de confiance.

## Exploitation

- **Mesures et alertes.** Les intervalles par défaut sont 18 à 26 °C et 40 à 60 % inclus. Un dépassement suffit. Le délai entre deux alertes du même type pour une plante est de 300 s. Une lecture impossible entraîne un cycle ignoré.
- **Prévisions.** La station tente un calcul toutes les 10 min. Les fichiers de [ml/models](ml/models) sont fournis. Pour réentraîner les deux forêts sur [UCI Occupancy Detection](https://archive.ics.uci.edu/dataset/357/occupancy+detection), activer le venv puis lancer `python ml/train.py` à la racine. Cette commande remplace les modèles de prévision et leurs métadonnées. Elle n'entraîne pas le modèle de vision.
- **Interface.** Après une modification de React, exécuter `cd frontend && npm ci && npm run build` sur un poste équipé de Node.js, puis déployer le dossier `dist` actualisé. En développement, `npm run dev` utilise les cibles locales définies dans [vite.config.js](frontend/vite.config.js).
- **Exécution manuelle.** Avec les services correspondants arrêtés, `bash scripts/start_pi.sh` démarre uniquement l'API. Dans un autre terminal à la racine, lancer `source "$HOME/iot-env/bin/activate" && python pi/acquisition.py`. Éviter deux instances d'acquisition. Le script de démarrage interprète `.env` avec Bash. Utiliser un fichier de confiance compatible avec le shell.

## Diagnostic

| Symptôme | Premier contrôle |
|---|---|
| Aucune mesure récente | `journalctl -u plant-monitor-acquisition -n 50`, fichiers IIO et présence de la plante en base |
| API inaccessible | `journalctl -u plant-monitor-api -n 50` et état de MariaDB |
| API disponible mais page absente | Présence de `frontend/dist/index.html` et de ses ressources |
| Vidéo absente | `/api/camera/status`, puis `journalctl -u plant-monitor-ustreamer -n 50` |
| Vidéo disponible sans photo quotidienne | `journalctl -u plant-monitor-vision -n 50`, modèle et moteur LiteRT |
| Relevés absents de Power BI | Comparer les horodatages locaux et distants, puis actualiser l'import |

[Contrat HTTP et données](docs/CONTRACT.md) · [État de l'implémentation et limites](docs/ETAT.md)
