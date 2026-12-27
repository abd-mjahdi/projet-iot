-- =============================================================================
-- Schéma iot_db — Plant Growth Monitoring (ENSA Berrechid)
-- Compatible MariaDB 10.11 (Raspberry Pi local) et MySQL 8 (AWS RDS)
-- Charset : utf8mb4
--
-- On the Pi: run the whole file (install_pi.sh does this).
-- On RDS: run CREATE DATABASE / TABLE / INSERT, but not the LOCAL USER block.
-- RDS credentials belong in .env (RDS_USER / RDS_PASSWORD).
--
-- mesures(id, plante_id, datee, humidity, temperature).
-- Column name « datee » is intentional — do not rename it to « date ».
-- =============================================================================

CREATE DATABASE IF NOT EXISTS iot_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE iot_db;

-- ---------------------------------------------------------------------------
-- Plantes suivies (une plante pour la démo)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS plantes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nom VARCHAR(100) NOT NULL,
  espece VARCHAR(100) NOT NULL DEFAULT 'Plante d''intérieur',
  lieu VARCHAR(100) DEFAULT 'Salon'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- DHT11 samples (datee = timestamp)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mesures (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plante_id INT NOT NULL DEFAULT 1,
  datee DATETIME NOT NULL,
  humidity DECIMAL(5,2) NOT NULL,
  temperature DECIMAL(5,2) NOT NULL,
  INDEX idx_datee (datee),
  INDEX idx_plante_datee (plante_id, datee),
  CONSTRAINT fk_mesures_plante
    FOREIGN KEY (plante_id) REFERENCES plantes(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Alertes (température ou humidité hors plage 18–26 °C / 40–60 %)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS alertes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plante_id INT NOT NULL DEFAULT 1,
  datee DATETIME NOT NULL,
  type ENUM('temperature','humidity') NOT NULL,
  message VARCHAR(255) NOT NULL,
  valeur DECIMAL(5,2) NOT NULL,
  INDEX idx_plante_datee (plante_id, datee)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Prévisions 1–6 h (modèle sklearn, inférence sur les mesures DHT11 live)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS predictions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plante_id INT NOT NULL DEFAULT 1,
  generated_at DATETIME NOT NULL,
  horizon_hours TINYINT NOT NULL,
  temperature DECIMAL(5,2) NOT NULL,
  humidity DECIMAL(5,2) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Une photo JPEG par plante et par jour (stockée en base)
CREATE TABLE IF NOT EXISTS photos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plante_id INT NOT NULL DEFAULT 1,
  datee DATETIME NOT NULL,
  jour DATE NOT NULL,
  image_jpeg MEDIUMBLOB NOT NULL,
  temperature DECIMAL(5,2) DEFAULT NULL,
  humidity DECIMAL(5,2) DEFAULT NULL,
  UNIQUE KEY uniq_plante_jour (plante_id, jour),
  INDEX idx_plante_datee (plante_id, datee),
  CONSTRAINT fk_photos_plante
    FOREIGN KEY (plante_id) REFERENCES plantes(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Résultat du modèle vision (image temporaire, pas stockée)
CREATE TABLE IF NOT EXISTS vision (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plante_id INT NOT NULL DEFAULT 1,
  datee DATETIME NOT NULL,
  label VARCHAR(32) NOT NULL,
  status ENUM('HEALTHY','UNHEALTHY') NOT NULL,
  confidence DECIMAL(5,2) DEFAULT NULL,
  INDEX idx_plante_datee (plante_id, datee),
  CONSTRAINT fk_vision_plante
    FOREIGN KEY (plante_id) REFERENCES plantes(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Plante de démonstration (idempotent)
INSERT INTO plantes (id, nom, espece, lieu)
VALUES (1, 'Plante du salon', 'Plante d''intérieur', 'Salon')
ON DUPLICATE KEY UPDATE
  nom = VALUES(nom),
  espece = VALUES(espece),
  lieu = VALUES(lieu);

-- =============================================================================
-- LOCAL ONLY — do not run this block on AWS RDS
-- MariaDB on the Pi: iot / Iot#2026
-- '%' ne couvre pas toujours le socket Unix : on crée aussi localhost.
-- =============================================================================
CREATE USER IF NOT EXISTS 'iot'@'%' IDENTIFIED BY 'Iot#2026';
CREATE USER IF NOT EXISTS 'iot'@'localhost' IDENTIFIED BY 'Iot#2026';
GRANT ALL PRIVILEGES ON iot_db.* TO 'iot'@'%';
GRANT ALL PRIVILEGES ON iot_db.* TO 'iot'@'localhost';
FLUSH PRIVILEGES;
