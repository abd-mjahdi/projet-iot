# Install on the Raspberry Pi

This runs on **Raspberry Pi OS** (the official system for the Pi, the one that used to be called Raspbian).

Do this **on the Pi**, in SSH from the laptop.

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
2. Run `database/views_powerbi.sql`.
3. In Power BI Desktop, connect to MySQL / RDS. Guide: [`powerbi/GUIDE.md`](powerbi/GUIDE.md).

---

## If something fails

| Problem | Command |
|---------|---------|
| Website does not open | `journalctl -u plant-monitor-api -f` |
| No temperature / LCD blank | `journalctl -u plant-monitor-acquisition -f` |

The trained model is already in the repo. You do **not** need `npm` or `python ml/train.py` on the Pi.
