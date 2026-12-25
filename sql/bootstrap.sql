-- Run once in a trusted administrator session on MySQL >= 8.0.18.
-- Save both generated passwords securely. Do not commit the output.
CREATE DATABASE qualitrack CHARACTER SET utf8mb4;
CREATE USER 'qt_loader'@'localhost' IDENTIFIED BY RANDOM PASSWORD;
GRANT CREATE, SELECT, INSERT, REFERENCES ON qualitrack.* TO 'qt_loader'@'localhost';
CREATE USER 'qt_app'@'localhost' IDENTIFIED BY RANDOM PASSWORD;
GRANT SELECT ON qualitrack.* TO 'qt_app'@'localhost';
