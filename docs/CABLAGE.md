# Câblage — Raspberry Pi 5

Alimentation coupée pendant le montage.

## DHT11 (3 broches)

| DHT11 | Pi |
|-------|-----|
| VCC   | Pin 1 (3,3 V) |
| DATA  | Pin 7 (GPIO4) |
| GND   | Pin 6 (GND) |

Si le module n’a pas de résistance interne : pull-up **10 kΩ** entre DATA et VCC.

## LCD 16×2 I2C (PCF8574)

| LCD | Pi |
|-----|-----|
| VCC | Pin 2 (5 V) |
| GND | Pin 9 (GND) |
| SDA | Pin 3 (GPIO2) |
| SCL | Pin 5 (GPIO3) |

Activer I2C : `sudo raspi-config` → Interface Options → I2C.  
Vérifier l’adresse : `sudo i2cdetect -y 1` (souvent `0x27` ou `0x3F`).  
Si `0x3F` : mettre `LCD_I2C_ADDRESS=0x3F` dans `.env`.

## LED (une couleur)

| LED | Pi |
|-----|-----|
| Anode (+) via résistance **220 Ω** | Pin 11 (GPIO17) |
| Cathode (−) | GND (ex. Pin 9 occupé → Pin 14) |

**Off** = plante OK. **Clignote** = hors plage (T ou H).

## Buzzer

| Buzzer | Pi |
|--------|-----|
| +      | Pin 13 (GPIO27) |
| −      | GND |

Bip court quand on **entre** hors plage.

## Webcam USB

Brancher sur un port USB du Pi. Périphérique typique : `/dev/video0`.  
Dans `.env` : `CAMERA_INDEX=0`.

## Broches utilisées (BCM)

- GPIO4  DHT11  
- GPIO2 / GPIO3  LCD I2C  
- GPIO17 LED  
- GPIO27 Buzzer  

Ne pas réutiliser ces GPIO pour autre chose.
