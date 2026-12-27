# Power BI et copie AWS RDS

Le dépôt fournit quatre vues SQL et des [mesures DAX](dax_mesures.txt). Le fichier de rapport Power BI est exclu du dépôt technique. Le tableau de bord React lit MariaDB sur le Pi indépendamment de Power BI.

## Préparer la source

1. Sur une base MySQL RDS autorisée, examiner [schema.sql](../database/schema.sql). Pour une base neuve, exécuter uniquement la partie **avant** le commentaire `-- LOCAL ONLY`. Ne pas importer les comptes locaux ni les privilèges du Pi. Sur une base existante, vérifier en particulier la mise à jour de la plante 1 par l'instruction d'initialisation.
2. Appliquer [views_powerbi.sql](../database/views_powerbi.sql) sur RDS. Les deux fichiers ciblent `iot_db`. Le script d'installation du Pi n'exécute ces fichiers que localement.
3. Configurer `RDS_HOST`, `RDS_PORT`, `RDS_NAME`, `RDS_USER` et `RDS_PASSWORD` dans le fichier privé `.env` du Pi. Vérifier que la plante sélectionnée existe sur RDS. Redémarrer les services d'acquisition et de vision concernés.
4. Comparer ces résultats entre les deux bases avant l'import.

```sql
SELECT plante_id, COUNT(*) AS nb, MAX(datee) AS derniere_mesure
FROM mesures GROUP BY plante_id;
```

Chaque écriture distante est facultative. Les échecs ne sont pas rejoués automatiquement. Des identifiants différents peuvent désigner la même observation. Comparer par plante et horodatage.

## Construire le rapport

Dans Power BI Desktop, choisir la source MySQL, indiquer le serveur RDS et la base `iot_db`, puis utiliser le mode Import avec un compte de lecture. Actualiser les données après de nouveaux relevés.

Importer `plantes`, `mesures` et `alertes`. Relier `plantes[id]` aux colonnes `plante_id` des deux tables de faits. Utiliser le type date/heure pour `datee` et des nombres décimaux pour les deux grandeurs.

| Vue | Usage proposé | Point de vigilance |
|---|---|---|
| `v_kpi` | Volume, extrêmes, moyennes et dernière mesure | Agrégat global, toutes plantes confondues. |
| `v_mesures_heure` | Évolution horaire par plante | Contrôler le nombre de relevés avant d'interpréter une moyenne. |
| `v_confort` | Pourcentage conforme par plante | Agrégat sur l'historique complet. Pour une période filtrée, utiliser les mesures brutes et le DAX. |
| `v_alertes_jour` | Alertes par jour | Le délai entre alertes réduit le nombre de lignes. Ce nombre ne mesure pas la durée hors plage. |

## Pourquoi les scores peuvent différer

- `% Temps Confort` donne une proportion de lignes à formater en pourcentage. Une période sans relevé n'entre pas dans le calcul.
- `Score Confort` calcule deux scores sur les **moyennes** du contexte filtré, avec des pénalités de 10 par degré et de 5 par point d'humidité. Il en fait ensuite la moyenne.
- L'[API](../docs/CONTRACT.md) pénalise la **dernière mesure** de 15 et 2 points respectivement. Pour un seul relevé à 27 °C et 50 %, Power BI donne 95 et l'API 85. La proportion conforme vaut 0 %.

Les seuils sont écrits directement dans le SQL et le DAX. Toute modification dans `.env` doit être reportée dans les formules et les références visuelles si les mêmes critères sont souhaités.
