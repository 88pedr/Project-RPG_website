-- MySQL initialization script for SITE_MUSHOKO
-- Creates the database, application user, and table

-- Create the database if not exists
CREATE DATABASE IF NOT EXISTS mushoko
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

-- Create the users table if not exists
CREATE TABLE IF NOT EXISTS mushoko.users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    argon2_hash VARCHAR(128) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Create the application user if not exists
-- Password read from DB_PASSWORD env variable (injected via env_file)
CREATE USER IF NOT EXISTS 'mushoko_app'@'%'
  IDENTIFIED WITH caching_sha2_password BY '${DB_PASSWORD}';

-- Grant restricted permissions on the database
GRANT SELECT, INSERT, CREATE, ALTER ON mushoko.* TO 'mushoko_app'@'%';

-- Grant specific permissions on the users table
GRANT SELECT, INSERT ON mushoko.users TO 'mushoko_app'@'%';

-- Apply privileges
FLUSH PRIVILEGES;