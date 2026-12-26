# Install on the Raspberry Pi

**Raspberry Pi OS** (official Pi system; used to be called Raspbian).  
Work **on the Pi**, over SSH from the laptop.

---

> **READ THIS FIRST — the old class TP is already on this Pi**
>
> A new folder is **not** enough. MariaDB is shared. The TP table `mesures` has only `id, datee, humidity, temperature`. This project also needs **`plante_id`**. The installer will **not** add it if the table already exists → inserts crash.
>
> - **Do not drop the whole OS.** After step 5, run **step 5b** (Pi + RDS if the TP table exists there).
> - **Stop the old `acquisition.py`** if it is still running (two scripts = garbage data).
> - TP used a **DHT22**; this code is **DHT11**. Same pin. If the board still has a DHT22, tell the team.
>
> Reuse is fine: MariaDB user `iot` / `Iot#2026`, venv `~/iot-env`, I2C, LCD `0x27`, GPIO4, PHP on port 80 (this site is **8000**).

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

### 4. Installer

A few minutes. Installs MariaDB packages, Python libs, I2C, services.

```bash
chmod +x scripts/install_pi.sh
./scripts/install_pi.sh
```

---

### 5. Upgrade the old TP table

The installer will not change an existing `mesures`. Keep old rows; this adds `plante_id = 1`.

```bash
sudo mariadb iot_db
```

```sql
ALTER TABLE mesures
  ADD COLUMN plante_id INT NOT NULL DEFAULT 1 AFTER id;
CREATE INDEX idx_plante_datee ON mesures (plante_id, datee);
DESCRIBE mesures;
EXIT;
```

If it says `Duplicate column name 'plante_id'`, it is already done — ignore it.  
`DESCRIBE` must show: `id`, `plante_id`, `datee`, `humidity`, `temperature`.

Stop the old TP script if it is still running:

```bash
ps aux | grep acquisition.py
```

Kill anything that is **not** `projet-iot/pi/acquisition.py`.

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

```bash
sudo systemctl start plant-monitor-acquisition plant-monitor-api
hostname -I
```

On the laptop: `http://IP_OF_THE_PI:8000`

---

### 9. Power BI (once, on RDS, not the Pi)

1. Run `database/schema.sql` — **skip** the `CREATE USER` block at the bottom.
2. If RDS `mesures` has no `plante_id`, run the same `ALTER TABLE` as step 5. Do not drop the table.
3. Run `database/views_powerbi.sql`.
4. Power BI Desktop → MySQL / RDS: [`powerbi/GUIDE.md`](powerbi/GUIDE.md).

---

### If it fails

| Problem | Command |
|---------|---------|
| Site does not open | `journalctl -u plant-monitor-api -f` |
| No temperature / blank LCD | `journalctl -u plant-monitor-acquisition -f` |

Model is already in the repo. No `npm` and no `python ml/train.py` on the Pi.
