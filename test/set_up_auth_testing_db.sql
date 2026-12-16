-- RUN THIS ONCE IN MARIADB BEFORE RUNNING TESTS (NEEDS ROOT ACCESS)

CREATE USER IF NOT EXISTS 'test_auth_user'@'localhost' IDENTIFIED BY 'tEs+6';
CREATE DATABASE IF NOT EXISTS test_auth_db;
GRANT ALL PRIVILEGES ON test_auth_db.* TO 'test_auth_user'@'localhost';

--  Run this command on your terminal:
--  macOS and linux:
--  sudo mariadb < test/set_up_auth_testing_db.sql
-- Windows (cmd):
-- mariadb -u root -p < test\set_up_auth_testing_db.sql
-- Windows (PowerShell):
-- mariadb -u root -p -e "source test/set_up_auth_testing_db.sql"