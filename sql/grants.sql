-- After qt.db has created the tables, run as the administrator.
GRANT INSERT ON qualitrack.investigation TO 'qt_app'@'localhost';
GRANT INSERT, UPDATE, DELETE ON qualitrack.capa TO 'qt_app'@'localhost';
ALTER USER 'qt_loader'@'localhost' ACCOUNT LOCK;
