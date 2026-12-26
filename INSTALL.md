# Install on the Raspberry Pi

**Raspberry Pi OS** (official Pi system; used to be called Raspbian).  
Work **on the Pi**, over SSH from the laptop.

---

> **READ THIS FIRST — start the database from scratch**
>
> The old class TP is already on this Pi. A **new folder is not enough**: MariaDB is shared. We **do not** patch the old `mesures` table. We **delete** the old database `iot_db` and let the installer create a new one.
>
> - **Do not reinstall Raspberry Pi OS.** Only drop `iot_db` (step 4). Old TP rows are gone. That is OK.
> - **Stop the old `acquisition.py`** if it is still running.
> - TP used a **DHT22**; this code is **DHT11**. Same pin. If the board still has a DHT22, tell the team.
>
> Keep: MariaDB the program, user `iot` / `Iot#2026`, venv `~/iot-env`, I2C, LCD, GPIO4. This site uses port **8000** (old PHP was port 80).

---

### 1. Wire the hardware

| Device | Where |
|--------|--------|
| DHT11 data | GPIO4 (pin 7) |
| LCD I2C SDA / SCL | GPIO2 / GPIO3 (pins 3 and 5) |
| LED | GPIO17 (pin 11) + 220 Ω |
| Buzzer | GPIO27 (pin 13) |
| Webcam | USB |

Full pinout: [`docs/CABLAGE.md`](docs/CABLAGE.md).

---

### 2. Clone (new folder)

```bash
cd ~
git clone https://github.com/abd-mjahdi/projet-iot.git
cd projet-iot
```

---

### 3. Config + AWS RDS

```bash
cp .env.example .env
```

In `.env`, set `RDS_HOST`, `RDS_USER`, `RDS_PASSWORD`, `RDS_NAME`.  
Leave local MariaDB lines as they are. Never put the password in Git.

---

### 4. Stop the old TP and delete `iot_db`

```bash
ps aux | grep acquisition.py
```

Kill the old TP script if you see it (not `projet-iot/pi/acquisition.py`).

Then wipe the old lab database only:

```bash
sudo mariadb -e "DROP DATABASE IF EXISTS iot_db;"
```

If `mariadb` is not found:

```bash
sudo mysql -e "DROP DATABASE IF EXISTS iot_db;"
```

If it says the command is unknown, MariaDB is not installed yet — skip this and go to step 5.

---

### 5. Installer

A few minutes. Recreates `iot_db` with the right tables, plus Python libs, I2C, services.

```bash
chmod +x scripts/install_pi.sh
./scripts/install_pi.sh
```

---

### 6. Reboot (first time, for I2C)

```bash
sudo reboot
```

SSH back in: `cd ~/projet-iot`

---

### 7. LCD address

```bash
sudo i2cdetect -y 1
```

`27` → OK. `3f` → in `.env` set `LCD_I2C_ADDRESS=0x3F`.

---

### 8. Start and open the site

Copy `plant_model.tflite` into `ml/models/` (next to `labels.txt`). Then:

```bash
sudo systemctl start plant-monitor-acquisition plant-monitor-api plant-monitor-ustreamer plant-monitor-vision
hostname -I
```

On the laptop: `http://IP_OF_THE_PI:8000`  
Live camera is on that page (`/stream` → ustreamer `:8080`). Direct URL on the Pi: `http://IP_OF_THE_PI:8080/stream`.

---

### 9. Power BI (once, on RDS, not the Pi)

Same idea: **new database**, do not alter the old TP table.

1. Drop the old RDS database (or only `iot_db` if that is what the TP created).
2. Run `database/schema.sql` — **skip** the `CREATE USER` block at the bottom.
3. Run `database/views_powerbi.sql`.
4. Power BI Desktop → MySQL / RDS: [`powerbi/GUIDE.md`](powerbi/GUIDE.md).

---

### If it fails

| Problem | Command |
|---------|---------|
| Site does not open | `journalctl -u plant-monitor-api -f` |
| No temperature / blank LCD | `journalctl -u plant-monitor-acquisition -f` |
| Black camera | `journalctl -u plant-monitor-ustreamer -f` |
| No visual IA status | `journalctl -u plant-monitor-vision -f` — check `ml/models/plant_model.tflite` |

T/H forecast models are already in the repo. Put **your** TFLite file in `ml/models/plant_model.tflite`. No `npm` on the Pi.
