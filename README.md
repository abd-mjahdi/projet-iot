# Plant Growth Monitoring — ENSA Berrechid

Système IoT de suivi d’une **plante d’intérieur** : température et humidité lues sur un **DHT11 réel**, affichage LCD, LED / buzzer d’alerte, webcam USB, dashboard web (React + FastAPI), prévisions 1–6 h (scikit-learn), et rapports Power BI sur une copie cloud.

Projet de démonstration (4 étudiants). **Pas d’authentification.** Interface en **français**. **Pas de capteurs simulés** : les valeurs live viennent du DHT11.

---

## Ce que fait le projet

- Mesure périodique **température / humidité** (DHT11, GPIO4).
- Affiche T/H actuelles sur le **LCD 16×2** (ligne 1) et la **prévision** (ligne 2).
- **LED GPIO17** : éteinte = dans la plage ; clignote = hors plage.
- **Buzzer GPIO27** : bip court **à l’entrée** hors plage (pas un son continu).
- Enregistre les mesures dans **MariaDB locale** et, si Internet est là, dans **AWS RDS**.
- Dashboard sur le Pi : graphiques, alertes, flux webcam.
- Power BI lit **uniquement RDS** (jamais la base du Pi, jamais le frontend).

Plages plante d’intérieur :

| Grandeur      | OK        | Hors plage        |
|---------------|-----------|-------------------|
| Température   | 18–26 °C  | < 18 ou > 26 °C   |
| Humidité      | 40–60 %   | < 40 ou > 60 %    |

---

## Équipe — qui fait quoi

| Rôle | Dossier | Responsabilité |
|------|---------|----------------|
| Logiciel 1 | `frontend/` | UI React (français), proxy `/api`, pages KPI / courbes / caméra |
| Logiciel 2 | `backend/` + `database/` | FastAPI, schéma MariaDB/RDS, écriture double base, contrat `docs/CONTRACT.md` |
| Logiciel 3 | `pi/` + `ml/` | `acquisition.py` (GPIO, LCD, LED, buzzer), webcam, `ml/train.py`, modèle sklearn |
| Matériel | câblage | DHT11, LCD I2C, LED, buzzer, webcam USB — **ne pas inverser VCC/GND** |

Contrat API / tables : [`docs/CONTRACT.md`](docs/CONTRACT.md).

---

## Architecture

```mermaid
flowchart LR
  subgraph HW["Capteurs et actionneurs"]
    DHT11["DHT11 DATA GPIO4"]
    CAM["Webcam USB /dev/video0"]
    LCD["LCD 16x2 I2C 0x27\nSDA GPIO2 / SCL GPIO3"]
    LED["LED GPIO17"]
    BZ["Buzzer GPIO27"]
  end

  subgraph PI["Raspberry Pi 5"]
    ACQ["pi/acquisition.py"]
    API["FastAPI :8000"]
    SKL["sklearn — prévisions 1–6 h"]
    MDB[("MariaDB locale\niot_db")]
  end

  UI["Dashboard React\nhttp://IP_PI:8000"]
  RDS[("AWS RDS MySQL\niot_db")]
  PBI["Power BI Desktop"]

  DHT11 --> ACQ
  CAM --> API
  ACQ --> LCD
  ACQ --> LED
  ACQ --> BZ
  ACQ --> SKL
  ACQ -->|"source de vérité"| MDB
  ACQ -->|"best-effort"| RDS
  API --> MDB
  API -->|"best-effort"| RDS
  UI -->|"JSON /api uniquement"| API
  PBI -->|"vues + mesures"| RDS
```

Le **frontend ne se connecte jamais à RDS**. Seuls le backend et le programme d’acquisition écrivent sur les deux bases.

---

## Pourquoi deux bases de données ?

| Base | Rôle |
|------|------|
| **MariaDB locale** (`iot_db` sur le Pi) | **Source de vérité** du dashboard. Marche **sans Internet** (salle, coupure ADSL). |
| **AWS RDS MySQL** (même schéma) | **Power BI** + **sauvegarde cloud**. Écriture best-effort : si le réseau tombe, on continue en local et on rattrape plus tard. |

Identifiants **locaux** (TP de classe) : utilisateur `iot`, mot de passe `Iot#2026`, base `iot_db`.  
Identifiants **RDS** : uniquement dans `.env` (`RDS_HOST`, `RDS_USER`, `RDS_PASSWORD`). **Aucune valeur réelle n’est dans ce dépôt.** Copier `.env.example` → `.env`.

Sur RDS, **ne pas** créer l’utilisateur `iot` du TP : utiliser le compte AWS (`RDS_USER`). Le bloc `CREATE USER` de `database/schema.sql` est réservé au Pi.

---

## Modèle ML — rester honnête

Le modèle sklearn est **entraîné sur le jeu public [UCI Occupancy Detection](https://archive.ics.uci.edu/dataset/357/occupancy+detection)** (température, humidité, etc., relevés dans des **bureaux**, pas dans une serre).

- Ce n’est **pas** un dataset de croissance végétale.
- Nous n’avons pas des mois de mesures de notre plante avant la démo : on réutilise des séries T/H publiques pour apprendre une dynamique, puis on **infère** sur les lectures **live du DHT11**.
- Les valeurs affichées « maintenant » viennent **uniquement du DHT11**, jamais du CSV UCI.
- Les prévisions portent sur les **horizons 1 à 6 heures**.

Entraînement :

```bash
source "$HOME/iot-env/bin/activate"   # ou /home/pi/iot-env
python ml/train.py
```

Le README / l’API exposent `trained_on: "UCI Occupancy Detection (public)"`. Ne pas inventer une précision agronomique.

---

## Structure du dépôt

```
projet iot/
├── backend/              # FastAPI (logiciel 2)
├── frontend/             # React (logiciel 1)
├── pi/                   # acquisition GPIO + LCD (logiciel 3)
├── ml/                   # train.py + modèle (logiciel 3)
├── database/
│   ├── schema.sql        # iot_db, tables, user local iot
│   └── views_powerbi.sql # v_kpi, v_mesures_heure, v_confort, v_alertes_jour
├── powerbi/
│   ├── GUIDE.md          # connexion RDS, pages, DAX
│   └── dax_mesures.txt   # mesures à coller
├── scripts/
│   ├── install_pi.sh
│   ├── start_pi.sh
│   ├── plant-monitor-acquisition.service
│   └── plant-monitor-api.service
├── docs/CONTRACT.md
├── .env.example
└── README.md
```

---

## Brochage (BCM, Raspberry Pi 5)

| Composant | GPIO / bus | Broche physique | Notes |
|-----------|------------|-----------------|-------|
| DHT11 DATA | **GPIO4** | Pin 7 | Module 3 broches ; pull-up 10 kΩ DATA–VCC si besoin |
| DHT11 VCC | 3,3 V | Pin 1 | 3,3 V recommandé côté Pi |
| DHT11 GND | GND | Pin 6 | — |
| LCD SDA | **GPIO2** | Pin 3 | I2C1, PCF8574 adresse **0x27** |
| LCD SCL | **GPIO3** | Pin 5 | — |
| LCD VCC | 5 V | Pin 2 ou 4 | Le rétroéclairage LCD veut du 5 V |
| LCD GND | GND | Pin 9 | — |
| LED | **GPIO17** | Pin 11 | Résistance 220–330 Ω en série |
| Buzzer | **GPIO27** | Pin 13 | Buzzer actif : + sur GPIO, − sur GND |
| Webcam | USB | port USB | `/dev/video0` (`CAMERA_INDEX=0`) |

Comportement logiciel :

- LCD ligne 1 : T/H actuelles ; ligne 2 : prédiction.
- LED **éteinte** = OK ; **clignote** = hors plage.
- Buzzer : **bip court** seulement quand on **entre** hors plage.

---

## Câblage (référent matériel)

### DHT11 (module 3 broches, vue de face, grille vers vous, broches en bas)

Typiquement **VCC | DATA | GND** de gauche à droite (vérifier le sérigraphiage du module) :

1. **VCC** → Pin 1 (3,3 V).
2. **DATA** → Pin 7 (GPIO4).
3. **GND** → Pin 6.

Si le module **n’a pas** de résistance déjà soudée entre DATA et VCC : ajouter **10 kΩ** entre DATA et VCC. Beaucoup de petits modules bleus l’ont déjà.

Alimentation 5 V possible sur certains modules, mais **3,3 V** évite un niveau logique trop haut sur le GPIO du Pi 5.

### LCD 16×2 + backpack I2C PCF8574

1. **GND** → GND, **VCC** → 5 V, **SDA** → Pin 3, **SCL** → Pin 5.
2. Après activation I2C : `sudo i2cdetect -y 1` → un `27` (parfois `3F`). Ajuster `LCD_I2C_ADDRESS` dans `.env` si 0x3F.
3. Potentiomètre au dos du backpack : contrast (si l’écran est blanc ou noir, tourner).

### LED

GPIO17 (Pin 11) → **résistance 220–330 Ω** → anode (longue patte) de la LED → cathode → GND.  
**Ne pas** brancher la LED sans résistance.

### Buzzer actif

GPIO27 (Pin 13) → broche **+** du buzzer ; **−** → GND.  
Un buzzer passif nécessiterait un PWM : pour la démo, prendre un **actif** (bip ON/OFF).

### Webcam USB

Brancher sur n’importe quel USB du Pi. Vérifier :

```bash
ls -l /dev/video0
v4l2-ctl --list-devices
```

---

## Configuration `.env`

```bash
cp .env.example .env
# Éditer .env : surtout RDS_HOST, RDS_USER, RDS_PASSWORD
# Ne jamais committer .env
```

Variables utiles (déjà dans `.env.example`) :

| Variable | Défaut / rôle |
|----------|----------------|
| `LOCAL_DB_*` | `localhost`, `iot`, `Iot#2026`, `iot_db` |
| `RDS_*` | hôte RDS, user, mot de passe, `iot_db` — **à remplir**, pas d’exemple réel |
| `GPIO_DHT` / `GPIO_LED` / `GPIO_BUZZER` | 4 / 17 / 27 |
| `LCD_I2C_ADDRESS` | `0x27` |
| `TEMP_MIN` / `TEMP_MAX` | 18 / 26 |
| `HUM_MIN` / `HUM_MAX` | 40 / 60 |
| `SAMPLE_INTERVAL_SEC` | 30 |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8000` |

---

## Installation sur le Pi (SSH)

Sur le PC (remplacer l’IP) :

```bash
ssh pi@IP_PI
```

Déposer le projet (clé USB, `scp`, ou `git clone`). **Éviter l’espace** dans le chemin (`projet-iot` plutôt que `projet iot`).

```bash
cd ~/projet-iot          # ou le chemin réel du dépôt
chmod +x scripts/install_pi.sh scripts/start_pi.sh
./scripts/install_pi.sh
```

Le script (idempotent) :

1. Installe Python, `libgpiod`, `i2c-tools`, MariaDB, `ffmpeg`, `v4l-utils`, deps OpenCV.
2. Active **I2C** (`raspi-config nonint do_i2c 0`).
3. Crée le venv **`/home/pi/iot-env`** (ou `$HOME/iot-env`).
4. `pip install -r` `backend/requirements.txt`, `pi/requirements.txt`, `ml/requirements.txt`.
5. Importe `database/schema.sql` (base `iot_db`, user `iot`).
6. Installe `plant-monitor-acquisition.service` et `plant-monitor-api.service`.

Si I2C vient d’être activé : `sudo reboot`, puis reconnecter le SSH.

Compléter `.env` (RDS). Entraîner le modèle (voir plus haut). Puis :

```bash
sudo systemctl start plant-monitor-acquisition plant-monitor-api
sudo systemctl status plant-monitor-acquisition plant-monitor-api
```

Ou, sans systemd pour l’API :

```bash
./scripts/start_pi.sh
```

`start_pi.sh` active le venv et lance **uvicorn** (`backend.app.main:app`). L’acquisition reste à démarrer à part :

```bash
sudo systemctl start plant-monitor-acquisition
# ou, second terminal :
source "$HOME/iot-env/bin/activate"
python pi/acquisition.py
# API manuelle :
# uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

---

## Ouvrir le dashboard

En production, FastAPI sert `frontend/dist`. En dev, Vite proxy `/api` → `http://127.0.0.1:8000`.

Depuis un navigateur sur le **même réseau** que le Pi :

```text
http://IP_PI:8000
```

Santé de l’API : `http://IP_PI:8000/api/health`  
IP du Pi : `hostname -I` sur le Pi, ou l’interface de votre box.

Pas de login. UI en français.

---

## Power BI

1. Importer le schéma **sans** le bloc utilisateur `iot` sur RDS, puis les vues :

   ```bash
   # Utiliser les variables du .env — jamais un mot de passe en clair dans un commit
   mysql -h "$RDS_HOST" -P "$RDS_PORT" -u "$RDS_USER" -p"$RDS_PASSWORD" < database/schema.sql
   mysql -h "$RDS_HOST" -P "$RDS_PORT" -u "$RDS_USER" -p"$RDS_PASSWORD" iot_db < database/views_powerbi.sql
   ```

2. Power BI Desktop → **Obtenir les données** → **MySQL** → serveur = `RDS_HOST`, base `iot_db`.
3. Charger `mesures`, `alertes`, vues `v_kpi`, `v_mesures_heure`, `v_confort`, `v_alertes_jour`.
4. Coller les mesures DAX de [`powerbi/dax_mesures.txt`](powerbi/dax_mesures.txt) (Temp Moyenne, Hum Moyenne, Nb Mesures, min/max, % confort, Nb alertes 24h, Score confort 0–100).
5. Pages : vue d’ensemble (cartes + jauge humidité 0–100 + slicer date), courbes T/H avec lignes 18–26 et 40–60, nuage humidité vs température, alertes.

Guide pas à pas : [`powerbi/GUIDE.md`](powerbi/GUIDE.md).

**Ne jamais publier le mot de passe RDS.** Ne pas versionner de `.pbix`.

---

## Dépannage rapide

| Symptôme | Piste |
|----------|--------|
| `i2cdetect` vide | I2C off → `install_pi.sh` + reboot ; SDA/SCL inversés ; 5 V LCD débranché |
| LCD à 0x3F | `LCD_I2C_ADDRESS=0x3F` dans `.env` |
| DHT11 `None` / timeout | Pull-up 10 kΩ ; VCC 3,3 V ; câble court ; pas de lecture trop fréquente |
| LED toujours off | Sens de la LED ; résistance ; GPIO17 = Pin 11 (BCM, pas BOARD 17) |
| Pas de `/dev/video0` | Autre index (`CAMERA_INDEX`) ; câble USB données |
| Frontend OK, graphe vide | Acquisition arrêtée ; `systemctl status plant-monitor-acquisition` |
| Power BI refuse MySQL | Connector/NET ; security group 3306 vers **votre IP** ; mot de passe `.env` |
| RDS timeout, dashboard OK | Normal sans Internet : la vérité est locale |

Journaux :

```bash
journalctl -u plant-monitor-acquisition -f
journalctl -u plant-monitor-api -f
```

---

## Checklist démo

- [ ] DHT11 affiche une T/H réaliste (pas 0 / pas une constante inventée).
- [ ] LCD : ligne 1 = actuel, ligne 2 = prévision.
- [ ] Hors plage (souffler sur le DHT11 ou mains froides) : LED clignote, un bip, une ligne dans `alertes`.
- [ ] Retour dans la plage : LED s’éteint.
- [ ] Dashboard `http://IP_PI:8000` + webcam.
- [ ] Dire au jury : modèle **UCI Occupancy Detection (public)** ; live = **DHT11**.
- [ ] Power BI branché sur RDS, mot de passe **pas** à l’écran.
