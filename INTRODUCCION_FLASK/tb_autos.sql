-- Ejecutar en phpMyAdmin dentro de la base de datos flasktiid
USE flasktiid;

CREATE TABLE IF NOT EXISTS tb_autos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    marca VARCHAR(255) NOT NULL,
    modelo VARCHAR(255) NOT NULL,
    anio INT NOT NULL,
    color VARCHAR(255) NOT NULL
);
