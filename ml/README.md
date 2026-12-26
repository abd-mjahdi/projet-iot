# Machine learning — prévision T / H

Le modèle **n’est pas entraîné sur le DHT11** de ce projet.

## Jeu de données

[Occupancy Detection (UCI, public)](https://archive.ics.uci.edu/dataset/357/occupancy+detection).
Fichiers `datatraining.txt`, `datatest.txt`, `datatest2.txt` : température et humidité **intérieures** d’un bureau (2015), pas notre plante.

Nous n’affirmons pas que ces lignes viennent de notre capteur. Les mesures live (MariaDB, LCD, dashboard) viennent bien du DHT11.

## Entraînement

```bash
python ml/download_dataset.py
python ml/train.py
```

Random Forest scikit-learn, horizons **1 h … 6 h**. Artefacts :

- `ml/models/modele_temp.joblib`
- `ml/models/modele_hum.joblib`
- `ml/models/meta.json` (`trained_on`, features, métriques MAE/RMSE)

Si le téléchargement UCI échoue, `train.py` s’arrête sur une erreur claire, ou — uniquement dans ce cas — peut tomber sur un **profil synthétique intérieur** (gros avertissement + `trained_on` dans `meta.json`). Ce n’est alors ni l’UCI ni le DHT11.

## Inférence

`pi/acquisition.py` appelle `predict_next_6h()` sur les **vraies** mesures récentes et écrit la table `predictions`.
