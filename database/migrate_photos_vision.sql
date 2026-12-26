-- Safe on an existing iot_db (CREATE IF NOT EXISTS).
USE iot_db;

CREATE TABLE IF NOT EXISTS photos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plante_id INT NOT NULL DEFAULT 1,
  datee DATETIME NOT NULL,
  jour DATE NOT NULL,
  image_jpeg MEDIUMBLOB NOT NULL,
  temperature DECIMAL(5,2) DEFAULT NULL,
  humidity DECIMAL(5,2) DEFAULT NULL,
  UNIQUE KEY uniq_plante_jour (plante_id, jour),
  INDEX idx_plante_datee (plante_id, datee)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vision (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plante_id INT NOT NULL DEFAULT 1,
  datee DATETIME NOT NULL,
  label VARCHAR(32) NOT NULL,
  status ENUM('HEALTHY','UNHEALTHY') NOT NULL,
  confidence DECIMAL(5,2) DEFAULT NULL,
  INDEX idx_plante_datee (plante_id, datee)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
