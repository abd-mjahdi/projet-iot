-- =============================================================================
-- Vues Power BI — à exécuter sur AWS RDS (iot_db), aussi valables en local.
-- Prérequis : database/schema.sql déjà importé.
--
-- mysql -h "$RDS_HOST" -P "$RDS_PORT" -u "$RDS_USER" -p iot_db < database/views_powerbi.sql
-- (mot de passe : variable RDS_PASSWORD du .env — ne jamais le coller ici)
-- =============================================================================

USE iot_db;

-- KPI globaux : volume, extrêmes, dernière mesure
CREATE OR REPLACE VIEW v_kpi AS
SELECT
  COUNT(*)                         AS nb_mesures,
  ROUND(AVG(temperature), 2)       AS temp_avg,
  ROUND(MIN(temperature), 2)       AS temp_min,
  ROUND(MAX(temperature), 2)       AS temp_max,
  ROUND(AVG(humidity), 2)          AS hum_avg,
  ROUND(MIN(humidity), 2)          AS hum_min,
  ROUND(MAX(humidity), 2)          AS hum_max,
  MAX(datee)                       AS derniere_mesure
FROM mesures;

-- Moyennes horaires (agrégation légère pour les courbes Power BI)
CREATE OR REPLACE VIEW v_mesures_heure AS
SELECT
  plante_id,
  DATE(datee)                                          AS jour,
  HOUR(datee)                                          AS heure,
  TIMESTAMP(DATE(datee), MAKETIME(HOUR(datee), 0, 0))  AS periode,
  ROUND(AVG(temperature), 2)                           AS temp_avg,
  ROUND(MIN(temperature), 2)                           AS temp_min,
  ROUND(MAX(temperature), 2)                           AS temp_max,
  ROUND(AVG(humidity), 2)                              AS hum_avg,
  ROUND(MIN(humidity), 2)                              AS hum_min,
  ROUND(MAX(humidity), 2)                              AS hum_max,
  COUNT(*)                                             AS nb
FROM mesures
GROUP BY
  plante_id,
  DATE(datee),
  HOUR(datee),
  TIMESTAMP(DATE(datee), MAKETIME(HOUR(datee), 0, 0));

-- Part des mesures dans la zone confort plante d'intérieur
-- Température 18–26 °C  et  humidité 40–60 %
CREATE OR REPLACE VIEW v_confort AS
SELECT
  plante_id,
  COUNT(*) AS nb_mesures,
  SUM(
    CASE
      WHEN temperature BETWEEN 18 AND 26
       AND humidity BETWEEN 40 AND 60
      THEN 1 ELSE 0
    END
  ) AS nb_confort,
  ROUND(
    100.0 * SUM(
      CASE
        WHEN temperature BETWEEN 18 AND 26
         AND humidity BETWEEN 40 AND 60
        THEN 1 ELSE 0
      END
    ) / NULLIF(COUNT(*), 0),
    2
  ) AS pct_confort
FROM mesures
GROUP BY plante_id;

-- Nombre d'alertes par jour et par type
CREATE OR REPLACE VIEW v_alertes_jour AS
SELECT
  plante_id,
  DATE(datee) AS jour,
  type,
  COUNT(*)    AS nb_alertes
FROM alertes
GROUP BY plante_id, DATE(datee), type;
