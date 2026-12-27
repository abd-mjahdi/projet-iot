# Wiring — Raspberry Pi 5

Power off the Pi while wiring.

## DHT11 (3 pins)

| DHT11 | Pi |
|-------|-----|
| VCC | Pin 1 (3.3 V) |
| DATA | Pin 7 (GPIO4) |
| GND | Pin 6 (GND) |

If the module has no onboard pull-up, add **10 kΩ** between DATA and VCC.

## LCD 16×2 I2C (PCF8574)

| LCD | Pi |
|-----|-----|
| VCC | Pin 2 (5 V) |
| GND | Pin 9 (GND) |
| SDA | Pin 3 (GPIO2) |
| SCL | Pin 5 (GPIO3) |

Enable I2C: `sudo raspi-config` → Interface Options → I2C.  
Check the address: `sudo i2cdetect -y 1` (`0x27` or `0x3F`).  
If `0x3F`, set `LCD_I2C_ADDRESS=0x3F` in `.env`.

## LED

| LED | Pi |
|-----|-----|
| Anode (+) through **220 Ω** | Pin 11 (GPIO17) |
| Cathode (−) | GND |

Off = in range. Blinking = temperature or humidity out of range.

## Buzzer

| Buzzer | Pi |
|--------|-----|
| + | Pin 13 (GPIO27) |
| − | GND |

Short beep when values go out of range.

## USB webcam

Plug into any USB port. Typical device: `/dev/video0`.  
In `.env`: `CAMERA_INDEX=0`.

## Pins used (BCM)

- GPIO4 — DHT11
- GPIO2 / GPIO3 — LCD I2C
- GPIO17 — LED
- GPIO27 — buzzer
