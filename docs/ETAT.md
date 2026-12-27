# État de l'implémentation

Cette revue distingue le montage déclaré par l'équipe, les fonctions présentes dans le code et les résultats vérifiés. Un fichier de service ou un modèle enregistré ne prouve pas qu'il fonctionne sur le Pi.

## Montage et périmètre

L'équipe utilise le Raspberry Pi 5, le DHT11, l'écran LCD et la caméra USB. **La LED et le buzzer n'ont pas été utilisés.** Les alertes du projet se consultent dans le tableau de bord à partir de la table `alertes`.

[Le pilote](../pi/hardware.py) tente encore d'initialiser ces deux sorties sur GPIO17 et GPIO27 par défaut. [La boucle](../pi/acquisition.py) appelle encore `set_alarm`, `set_ok` et `beep`. Même sans accessoires, ces broches peuvent donc être réservées. Retirer une variable de l'exemple de configuration ne désactive pas les valeurs par défaut. Une suppression complète nécessiterait une modification des pilotes et de la boucle.

## Fonctions présentes et limites

| Domaine | Ce que fait le code | Limite ou travail restant |
|---|---|---|
| Acquisition | Mesure l'air toutes les 30 s par défaut et enregistre une plante à la fois. | Le chemin IIO est fixe. Une lecture absente laisse la dernière valeur visible. Vérifier son âge. |
| Interface | Affiche l'historique sur 24 h, les statistiques, les alertes et la galerie. | Le rafraîchissement des mesures toutes les 5 s ne change pas la fréquence du capteur. Les seuils de [React](../frontend/src/utils.js) sont fixes. |
| Vidéo | [uStreamer](../scripts/plant-monitor-ustreamer.service) fournit le flux et les captures. | Le module OpenCV `backend/app/camera.py` n'est pas utilisé par les routes actuelles. Toutes les plantes partagent la même source vidéo. |
| Vision | [pi/vision.py](../pi/vision.py) analyse chaque plante environ toutes les 15 min et conserve au plus une photo par jour et par plante après succès. | Le modèle LiteRT et les classes `healthy` et `problem` sont fournis. Le dépôt ne contient ni entraînement de ce modèle ni évaluation sur des images annotées de l'équipe. |
| Prévisions | Deux forêts aléatoires estiment six échéances horaires. L'API peut aussi calculer un lot à la demande. | L'acquisition remplace le lot précédent. Pour mesurer l'erreur locale, archiver chaque lot avec sa date et ses échéances. |
| RDS | Copie les mesures, les alertes, les prévisions de la station et les résultats de vision périodiques. | [pi/db.py](../pi/db.py) crée un fil d'exécution par requête distante. L'ordre des suppressions et insertions n'est pas garanti. Aucun rattrapage persistant. |
| Power BI | Le dépôt fournit les vues et les calculs DAX. | Aucun rapport PBIX versionné ici. Le [score DAX](../powerbi/GUIDE.md) et celui de l'API diffèrent. |

## Portée des résultats de prévision

Les [métadonnées](../ml/models/meta.json) indiquent 3 224 observations d'apprentissage et 806 de test sur UCI Occupancy Detection. L'erreur absolue moyenne de température vaut 0,2244 °C à 1 h et 0,5311 °C à 6 h. Pour l'humidité relative, elle vaut respectivement 0,6645 et 2,5042 points. Ces chiffres concernent le jeu public.

Deux contrôles sont nécessaires avant de généraliser ces résultats.

1. [L'entraînement](../ml/train.py) construit les cibles futures par décalage de lignes avant le découpage chronologique. À cinq minutes par pas, les 72 dernières lignes d'apprentissage peuvent utiliser, à 6 h, des observations de la période de test. Séparer les périodes selon la date des cibles et vérifier la continuité des horodatages après suppression des intervalles vides.
2. [L'inférence](../ml/predict.py) propage la dernière valeur connue en cas de trou. Sur le Pi, comparer séparément chaque horizon à une référence qui reconduit la dernière observation, en signalant les périodes sans données.

## Vérifications reproductibles sur la station

1. Lire les fichiers IIO puis contrôler deux relevés successifs dans `/api/plants/1/current`. Comparer les mesures au LCD. Adapter l'identifiant à la plante configurée.
2. Sur une base de test, provoquer un franchissement de seuil, puis un retour dans la plage. Vérifier la date et le type dans `/alerts` sous la même plante. Le délai de 300 s s'applique séparément à chaque type.
3. Vérifier une capture, déclencher « Prédire maintenant », puis distinguer le résultat immédiat de la photo quotidienne du service périodique.
4. Comparer les dernières dates dans MariaDB et RDS avant et après une interruption de la liaison distante. Contrôler la complétude des six échéances.
5. Vérifier les services installés à partir de [scripts](../scripts). Les unités isolées de `pi/` et `backend/` ne sont pas les modèles utilisés par l'installateur.

Le dépôt ne fournit pas de suite de tests automatisés pour ces scénarios. Les essais matériels, le déploiement RDS et la précision de la vision restent à vérifier sur les équipements concernés.
