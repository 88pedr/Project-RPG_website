"""Database module for MySQL connection and user table management.

Reads configuration from environment variables (DB_HOST, DB_PORT, DB_NAME,
DB_USER, DB_PASSWORD). These should be set via .env file or Docker Compose
env_file directive.

The mysql service uses the init.sql startup script to initialize the database.
The application connects using the configured credentials.

Argon2id PasswordHasher is configured with unique salt per password,
ensuring two accounts with the same password have different hashes.
"""

import os
import logging
from typing import Optional

import mysql.connector
from mysql.connector import errorcode
from argon2 import PasswordHasher

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Argon2 hasher instance - uses Argon2id by default
password_hasher = PasswordHasher()


def get_db_connection() -> mysql.connector.connection.MySQLConnection:
    """Get a connection to the MySQL database.

    Reads from required environment variables with no defaults - will raise
    ValueError if any are missing, forcing explicit configuration.

    The mysql service is expected to have its database already configured
    via the init.sql startup script.
    """
    required_vars = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        raise ValueError(
            f"Missing required environment variables: {', '.join(missing)}. "
            "Set these in your .env file or Docker Compose configuration."
        )

    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
        )
        return connection
    except mysql.connector.Error as err:
        logger.error(f"Database connection error: {err}")
        raise


def init_db(connection: mysql.connector.connection.MySQLConnection) -> None:
    """Initialize the database with the users table if it doesn't exist.

    Creates the table idempotently - safe to call on every application start.
    This connects as the application user, so the table must already exist
    or be created by another mechanism (e.g., init.sql).
    """
    try:
        cursor = connection.cursor()

        # Create users table if not exists
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(255) NOT NULL UNIQUE,
                argon2_hash VARCHAR(128) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_email (email)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )

        connection.commit()
        cursor.close()
        logger.info("Database initialized: users table verified/created.")
    except mysql.connector.Error as err:
        logger.error(f"Database initialization error: {err}")
        raise


def register_user(connection: mysql.connector.connection.MySQLConnection,
                  email: str, password: str, nome_personagem: str | None = None) -> dict:
    """Register a new user with email and password.

    Uses Argon2id for password hashing (automatically generates unique salt).
    Handles duplicate email errors.
    Returns a dict with status and user data.
    """
    try:
        # Hash the password with Argon2id (automatically generates unique salt)
        argon2_hash = password_hasher.hash(password)

        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO users (email, argon2_hash, nome_personagem) VALUES (%s, %s, %s)",
            (email, argon2_hash, nome_personagem),
        )
        user_id = cursor.lastrowid
        connection.commit()
        cursor.close()

        return {
            "status": "success",
            "user_id": user_id,
            "email": email,
            "argon2_hash": argon2_hash,
        }
    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_DUP_ENTRY:
            logger.warning(f"Duplicate email attempt: {email}")
            return {"status": "error", "message": "E-mail already registered."}
        logger.error(f"Registration error: {err}")
        raise


def verify_user(connection: mysql.connector.connection.MySQLConnection, email: str, password: str) -> Optional[dict]:
    """Verify a user's credentials.

    Looks up the user by email, verifies the password using Argon2id.
    Returns user data if valid, None if not found or invalid credentials.
    """
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, email, argon2_hash, nome_personagem FROM users WHERE email = %s FOR UPDATE",
            (email,),
        )
        user = cursor.fetchone()
        cursor.close()

        if user is None:
            return None

        try:
            password_hasher.verify(user["argon2_hash"], password)
            return {
                "id": user["id"],
                "email": user["email"],
                "verified": True,
                "nome_personagem": user["nome_personagem"],
            }
        except Exception:
            # Argon2 verification failed (wrong password)
            logger.warning(f"Password verification failed for: {email}")
            return None
    except mysql.connector.Error as err:
        logger.error(f"Verification query error: {err}")
        raise