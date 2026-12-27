"""Pilotes DHT11, LCD I2C, LED et buzzer — Raspberry Pi 5.

Les imports matériel sont encapsulés pour que le fichier reste lisible sous
Windows. Aucune valeur simulée : sans le matériel, les appels lèvent une erreur.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from config import (
    BEEP_DURATION_SEC,
    DHT_RETRIES,
    DHT_RETRY_DELAY_SEC,
    GPIO_BUZZER,
    GPIO_DHT,
    GPIO_LED,
    LCD_COLS,
    LCD_I2C_ADDRESS,
    LCD_I2C_PORT,
    LCD_ROWS,
    LED_BLINK_HZ,
)

log = logging.getLogger(__name__)

_IMPORT_ERROR: BaseException | None = None
_HAS_HW = False

board: Any = None
adafruit_dht: Any = None
LED: Any = None
Buzzer: Any = None
Device: Any = None
LGPIOFactory: Any = None
CharLCD: Any = None

try:
    import adafruit_dht as _adafruit_dht
    import board as _board
    from gpiozero import Buzzer as _Buzzer
    from gpiozero import Device as _Device
    from gpiozero import LED as _LED
    from gpiozero.pins.lgpio import LGPIOFactory as _LGPIOFactory
    from RPLCD.i2c import CharLCD as _CharLCD

    board = _board
    adafruit_dht = _adafruit_dht
    LED = _LED
    Buzzer = _Buzzer
    Device = _Device
    LGPIOFactory = _LGPIOFactory
    CharLCD = _CharLCD
    _HAS_HW = True
except Exception as exc:  # noqa: BLE001 — import Pi absent sous Windows
    _IMPORT_ERROR = exc
    log.debug("Imports matériel indisponibles: %s", exc)

_dht: Any = None
_led: Any = None
_buzzer: Any = None
_lcd: Any = None
_alarm_on = False
_initialized = False


def _require_hw() -> None:
    if not _HAS_HW:
        raise RuntimeError(
            "Matériel Raspberry Pi requis (gpiozero/lgpio, adafruit-dht, RPLCD). "
            f"Import: {_IMPORT_ERROR}"
        )


def init_hardware() -> None:
    """Initialise DHT11, LED, buzzer, LCD. À appeler une fois au démarrage."""
    global _dht, _led, _buzzer, _lcd, _initialized, _alarm_on
    _require_hw()
    if _initialized:
        return

    Device.pin_factory = LGPIOFactory()

    pin = getattr(board, f"D{GPIO_DHT}")
    # pulseio n'est pas fiable sur Pi 4/5 — bit-bang.
    _dht = adafruit_dht.DHT11(pin, use_pulseio=False)

    _alarm_on = False
    try:
        _led = LED(GPIO_LED, active_high=True)
        _led.off()
    except Exception as exc:
        log.warning("LED GPIO%d indisponible: %s", GPIO_LED, exc)
        _led = None
    try:
        _buzzer = Buzzer(GPIO_BUZZER, active_high=True)
        _buzzer.off()
    except Exception as exc:
        log.warning("Buzzer GPIO%d indisponible: %s", GPIO_BUZZER, exc)
        _buzzer = None

    try:
        _lcd = CharLCD(
            i2c_expander="PCF8574",
            address=LCD_I2C_ADDRESS,
            port=LCD_I2C_PORT,
            cols=LCD_COLS,
            rows=LCD_ROWS,
            auto_linebreaks=False,
        )
        _lcd.clear()
    except Exception as exc:
        log.warning("LCD I2C 0x%02X indisponible: %s", LCD_I2C_ADDRESS, exc)
        _lcd = None

    _initialized = True
    log.info(
        "Matériel OK — DHT GPIO%d, LED GPIO%d, buzzer GPIO%d, LCD 0x%02X",
        GPIO_DHT,
        GPIO_LED,
        GPIO_BUZZER,
        LCD_I2C_ADDRESS,
    )


def read_dht11() -> tuple[float, float]:
    """Lit (température °C, humidité %). Relance sur checksum ; lève après échecs."""
    if _dht is None:
        init_hardware()
    assert _dht is not None

    last_err: BaseException | None = None
    for attempt in range(1, DHT_RETRIES + 1):
        try:
            temperature = _dht.temperature
            humidity = _dht.humidity
            if temperature is None or humidity is None:
                raise RuntimeError("DHT11 a renvoyé None (checksum / timing)")
            return float(temperature), float(humidity)
        except Exception as exc:
            last_err = exc
            log.debug("DHT11 essai %s/%s: %s", attempt, DHT_RETRIES, exc)
            time.sleep(DHT_RETRY_DELAY_SEC)
    raise RuntimeError(
        f"DHT11 échec après {DHT_RETRIES} essais: {last_err}"
    ) from last_err


def _clip_lcd(text: str) -> str:
    return (text or "")[:LCD_COLS].ljust(LCD_COLS)


def lcd_write(line1: str, line2: str) -> None:
    """Écrit deux lignes (16 caractères). No-op si le LCD n'est pas là."""
    if _lcd is None:
        return
    try:
        _lcd.cursor_pos = (0, 0)
        _lcd.write_string(_clip_lcd(line1))
        if LCD_ROWS > 1:
            _lcd.cursor_pos = (1, 0)
            _lcd.write_string(_clip_lcd(line2))
    except Exception as exc:
        log.warning("Écriture LCD: %s", exc)


def set_ok() -> None:
    """LED éteinte = plante dans la plage."""
    global _alarm_on
    if _led is None:
        return
    try:
        _led.off()
    except Exception as exc:
        log.warning("LED off: %s", exc)
    _alarm_on = False


def set_alarm() -> None:
    """LED clignote ~2 Hz = température ou humidité hors plage."""
    global _alarm_on
    if _led is None:
        return
    if _alarm_on:
        return
    on_time = 0.5 / LED_BLINK_HZ
    try:
        _led.blink(on_time=on_time, off_time=on_time, background=True)
        _alarm_on = True
    except Exception as exc:
        log.warning("LED blink: %s", exc)


def beep(duration: float | None = None) -> None:
    """Bip court (entrée hors plage / rappel), pas un cri continu."""
    if _buzzer is None:
        return
    seconds = BEEP_DURATION_SEC if duration is None else duration
    try:
        _buzzer.on()
        time.sleep(seconds)
        _buzzer.off()
    except Exception as exc:
        log.warning("Buzzer: %s", exc)
        try:
            _buzzer.off()
        except Exception:
            pass


def close_hardware() -> None:
    global _dht, _led, _buzzer, _lcd, _initialized, _alarm_on
    if _buzzer is not None:
        try:
            _buzzer.off()
            _buzzer.close()
        except Exception:
            pass
    if _led is not None:
        try:
            _led.off()
            _led.close()
        except Exception:
            pass
    if _lcd is not None:
        try:
            _lcd.clear()
            _lcd.close()
        except Exception:
            pass
    if _dht is not None:
        try:
            _dht.exit()
        except Exception:
            pass
    _dht = None
    _led = None
    _buzzer = None
    _lcd = None
    _initialized = False
    _alarm_on = False
