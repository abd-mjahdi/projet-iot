# Install on the Raspberry Pi

This runs on **Raspberry Pi OS** (the official system for the Pi, the one that used to be called Raspbian).

Do this **on the Pi**, in SSH from the laptop.

---

> ## READ THIS FIRST — old class TP is already on this Pi
>
> You already did the IoT lab (TP) on this same Raspberry Pi. **This install is not 100% conflict-free.** Most things are fine. **One thing will break the project if you ignore it.**
>
> ### What clashes (important)
>
> The TP already created MariaDB database `iot_db` and table `mesures` with only:
>
> `id`, `datee`, `humidity`, `temperature`
>
> This project needs an extra column: **`plante_id`**, plus new tables `plantes`, `alertes`, `predictions`.
>
> The installer uses `CREATE TABLE IF NOT EXISTS`. If `mesures` already exists, MariaDB **keeps the old table** and does **not** add `plante_id`. Then the new code **crashes** when it inserts a reading.
>
> **Same problem on AWS RDS** if the TP already created `mesures` there.
>
> ### What is fine (do not panic)
>
> | Already on the Pi (TP) | This project | Conflict? |
> |------------------------|--------------|-----------|
> | MariaDB, user `iot` / `Iot#2026` | Same | No |
> | venv `~/iot-env` | Same folder, extra pip packages | No (it just adds libraries) |
> | I2C + LCD `0x27` | Same | No |
> | DHT on GPIO4 | Same pin | No |
> | PHP page on port 80 | This site on port **8000** | No |
> | LED GPIO17, buzzer GPIO27 | New | No, unless those pins are already used |
>
> ### Two extra traps
>
> 1. **Stop the old TP `acquisition.py`** if it is still running (a terminal, cron, or an old service). Two scripts writing every 30 seconds will mess up the data.
> 2. The TP used a **DHT22**. This project’s code is **DHT11**. Same pin, different chip. If the breadboard still has the DHT22, tell the team — the code must be switched to DHT22.
>
> ### What you must do (do not drop the database)
>
> Keep the old TP rows. After the installer (step 5), run the SQL in **step 5b** on the Pi. Do the same on RDS if that table already exists (step 10).

---

### 1. Wire the hardware

| Device | Where |
|--------|--------|
| DHT11 data | GPIO4 (physical pin 7) |
| LCD I2C SDA / SCL | GPIO2 / GPIO3 (pins 3 and 5) |
| LED | GPIO17 (pin 11) + 220 Ω resistor |
| Buzzer | GPIO27 (pin 13) |
| Webcam | USB port |

Full pinout: [`docs/CABLAGE.md`](docs/CABLAGE.md).

---

### 2. Clone the project

```bash
cd ~
git clone https://github.com/abd-mjahdi/projet-iot.git
cd projet-iot
```

---

### 3. Create the config file

```bash
cp .env.example .env
```

---

### 4. Fill in AWS RDS

Open `.env` and set these four lines (keep the local MariaDB lines as they are):

- `RDS_HOST`
- `RDS_USER`
- `RDS_PASSWORD`
- `RDS_NAME`

Never put the password in Git.

---

### 5. Run the installer

Takes a few minutes. It installs MariaDB, Python packages, I2C, and the services.

```bash
chmod +x scripts/install_pi.sh
./scripts/install_pi.sh
```

---

### 5b. Upgrade the old TP table (do this)

The installer will **not** change `mesures` if it already exists. Run this so the new column is added. Old TP rows are kept (`plante_id` becomes `1`).

```bash
sudo mariadb iot_db
```

Then paste:

```sql
-- Add the column only if the TP table is still the old one
ALTER TABLE mesures
  ADD COLUMN plante_id INT NOT NULL DEFAULT 1 AFTER id;

CREATE INDEX idx_plante_datee ON mesures (plante_id, datee);
```

If MariaDB says `Duplicate column name 'plante_id'`, the column is already there — that is OK, ignore it.

Check:

```sql
DESCRIBE mesures;
EXIT;
```

You should see: `id`, `plante_id`, `datee`, `humidity`, `temperature`.

Also **stop the old TP script** if it is still running:

```bash
# see if an old acquisition.py is alive
ps aux | grep acquisition.py
```

If you see the old TP file (not `pi/acquisition.py` from this repo), kill it so only this project writes to the database.

---

### 6. Reboot (needed the first time, for I2C)

```bash
sudo reboot
```

SSH again, then:

```bash
cd ~/projet-iot
```

---

### 7. Check the LCD address

```bash
sudo i2cdetect -y 1
```

- You see `27` → nothing to change  
- You see `3f` → in `.env` set `LCD_I2C_ADDRESS=0x3F`

---

### 8. Start the app

```bash
sudo systemctl start plant-monitor-acquisition plant-monitor-api
```

---

### 9. Open the website

On the laptop browser:

```text
http://IP_OF_THE_PI:8000
```

To get the Pi IP:

```bash
hostname -I
```

---

### 10. Power BI (once)

On **AWS RDS** (not on the Pi):

1. Run `database/schema.sql` — **skip** the `CREATE USER` block at the bottom.
2. If the TP already created `mesures` on RDS (no `plante_id`), run the same `ALTER TABLE` as in **step 5b**. Do **not** drop the table.
3. Run `database/views_powerbi.sql`.
4. In Power BI Desktop, connect to MySQL / RDS. Guide: [`powerbi/GUIDE.md`](powerbi/GUIDE.md).

---

## If something fails

| Problem | Command |
|---------|---------|
| Website does not open | `journalctl -u plant-monitor-api -f` |
| No temperature / LCD blank | `journalctl -u plant-monitor-acquisition -f` |

The trained model is already in the repo. You do **not** need `npm` or `python ml/train.py` on the Pi.
