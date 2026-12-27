# Matériel et configuration du Raspberry Pi

## Capteur nécessaire à l'acquisition

La station lit un DHT11 avec le pilote Linux IIO. Le montage de référence utilise DATA sur GPIO4 (BCM, broche physique 7), VCC sur 3,3 V et GND à la masse. Vérifier le brochage du module avant le raccordement, alimentation coupée.

Dans le fichier de démarrage actif du Pi (`/boot/firmware/config.txt` ou `/boot/config.txt` selon l'image), vérifier qu'il existe une seule déclaration active pour le capteur. Pour GPIO4, utiliser la syntaxe de l'[overlay Raspberry Pi dht11](https://raw.githubusercontent.com/raspberrypi/firmware/master/boot/overlays/README).

```ini
dtoverlay=dht11,gpiopin=4
```

Redémarrer après modification. Tester avec le compte qui exécute le service.

```bash
ls /sys/bus/iio/devices/
cd /sys/bus/iio/devices/iio:device0 || exit 1
cat name
cat in_temp_input in_humidityrelative_input
```

[Le pilote Python](../pi/hardware.py) exige ces deux fichiers sous **iio:device0** et divise chaque entier par 1 000. Il ne recherche pas le capteur sous un autre numéro. Si le DHT11 apparaît ailleurs, il faut adapter le chemin dans le pilote ou la configuration système. La variable `GPIO_DHT` sert au journal de démarrage. Changer sa valeur ne déplace pas le signal DATA.

## Afficheur du montage

Le LCD 16 × 2 utilise un adaptateur PCF8574 sur le bus I²C 1 (SDA sur GPIO2, broche 3, SCL sur GPIO3, broche 5). Vérifier son adresse avec `sudo i2cdetect -y 1`. Par défaut, `LCD_I2C_ADDRESS=0x27`. Adapter cette valeur dans `.env` si le module répond à une autre adresse.

La première ligne affiche les mesures, la deuxième la température prévue à une heure. La mention « Entrainement » signale une prévision absente, même si aucun entraînement n'est en cours. Une erreur d'initialisation de l'écran ne bloque pas à elle seule la collecte.

## Caméra indépendante de l'acquisition

L'[unité uStreamer](../scripts/plant-monitor-ustreamer.service) ouvre `/dev/video0` en MJPEG, avec une résolution demandée de 1280 × 720 à 30 images/s. Pour changer de périphérique, adapter l'argument `--device` de l'unité installée, recharger systemd et redémarrer le service. `CAMERA_INDEX` ne sélectionne pas la source de cette chaîne.

Les clients utilisent `USTREAMER_STREAM_URL` et `USTREAMER_SNAPSHOT_URL`. Par défaut, le flux et les captures proviennent de `127.0.0.1:8080`. Le tableau de bord conserve sa zone vidéo même si la caméra est absente.

[Retour au guide d'installation](../README.md)
