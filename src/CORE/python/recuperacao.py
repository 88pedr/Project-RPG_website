import logging
import os
import secrets
import smtplib
import ssl
from email.message import EmailMessage
from hashlib import sha256

from mysql.connector import Error, errorcode

from db import get_db_connection, password_hasher

logger = logging.getLogger(__name__)
LIMITE_TENTATIVAS = 5


def migrar_contas(connection):
    with connection.cursor() as cursor:
        cursor.execute("SHOW COLUMNS FROM users WHERE Field = 'nome_personagem'")
        if cursor.fetchone() is None:
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN nome_personagem VARCHAR(80) NULL")
            except Error as erro:
                if erro.errno != errorcode.ER_DUP_FIELDNAME:
                    raise
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                user_id INT PRIMARY KEY,
                segredo BINARY(32) NOT NULL UNIQUE,
                confirmado BOOLEAN NOT NULL DEFAULT FALSE,
                tentativas TINYINT UNSIGNED NOT NULL DEFAULT 0,
                solicitado_em DATETIME NOT NULL,
                expira_em DATETIME NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB
        """)

        cursor.execute("SHOW COLUMNS FROM password_resets WHERE Field = 'tentativas'")
        if cursor.fetchone() is None:
            try:
                cursor.execute("""
                    ALTER TABLE password_resets ADD COLUMN tentativas TINYINT UNSIGNED NOT NULL DEFAULT 0
                """)
            except Error as erro:
                if erro.errno != errorcode.ER_DUP_FIELDNAME:
                    raise


def resumo(segredo):
    return sha256(segredo.encode("ascii")).digest()


def iniciar(email, nome):
    host = os.getenv("SMTP_HOST")
    remetente = os.getenv("SMTP_FROM")
    if not host or not remetente:
        return

    codigo = secrets.token_urlsafe(18)
    with get_db_connection() as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT id, email FROM users WHERE email = %s
            AND nome_personagem <=> %s FOR UPDATE
        """, (email, nome or None))
        conta = cursor.fetchone()
        if conta is None:
            return
        user_id, destino = conta
        cursor.execute("""
            SELECT 1 FROM password_resets WHERE user_id = %s
            AND (solicitado_em > UTC_TIMESTAMP() - INTERVAL 1 MINUTE
                 OR (confirmado AND expira_em > UTC_TIMESTAMP()))
        """, (user_id,))
        if cursor.fetchone():
            return
        cursor.execute("DELETE FROM password_resets WHERE user_id = %s", (user_id,))
        cursor.execute("""
            INSERT INTO password_resets (user_id, segredo, solicitado_em, expira_em)
            VALUES (%s, %s, UTC_TIMESTAMP(), UTC_TIMESTAMP() + INTERVAL 10 MINUTE)
        """, (user_id, resumo(codigo)))
        connection.commit()

    mensagem = EmailMessage()
    mensagem["From"] = remetente
    mensagem["To"] = destino
    mensagem["Subject"] = "Mushoko - Código de recuperação"
    mensagem.set_content(f"Seu código é:\n\n{codigo}\n\nEle expira em 10 minutos.")
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
            if os.getenv("SMTP_STARTTLS", "1") != "0":
                smtp.starttls(context=ssl.create_default_context())
            if usuario := os.getenv("SMTP_USER"):
                smtp.login(usuario, os.environ["SMTP_PASSWORD"])
            smtp.send_message(mensagem)
    except (OSError, smtplib.SMTPException):
        logger.warning("Falha ao entregar um código de recuperação.")


def confirmar_codigo(email, codigo):
    reset_token = secrets.token_urlsafe(32)
    with get_db_connection() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE email = %s FOR UPDATE", (email,))
        conta = cursor.fetchone()
        if conta is None:
            return None
        user_id = conta[0]
        cursor.execute("""
            SELECT segredo FROM password_resets
            WHERE user_id = %s AND confirmado = FALSE AND expira_em > UTC_TIMESTAMP()
            AND tentativas < %s
            FOR UPDATE
        """, (user_id, LIMITE_TENTATIVAS))
        registro = cursor.fetchone()
        if registro is None:
            return None
        if not secrets.compare_digest(registro[0], resumo(codigo)):
            cursor.execute("UPDATE password_resets SET tentativas = tentativas + 1 WHERE user_id = %s",
                           (user_id,))
            connection.commit()
            return None
        cursor.execute("""
            UPDATE password_resets
            SET segredo = %s, confirmado = TRUE,
                expira_em = UTC_TIMESTAMP() + INTERVAL 10 MINUTE
            WHERE user_id = %s
        """, (resumo(reset_token), user_id))
        connection.commit()
    return reset_token


def trocar_senha(autorizacao, senha):
    chave = resumo(autorizacao)
    with get_db_connection() as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT user_id FROM password_resets
            WHERE segredo = %s AND confirmado = TRUE AND expira_em > UTC_TIMESTAMP()
        """, (chave,))
        conta = cursor.fetchone()
        if conta is None:
            return False
        # Mantém a mesma ordem de locks usada ao emitir um código.
        cursor.execute("SELECT id FROM users WHERE id = %s FOR UPDATE", (conta[0],))
        cursor.fetchone()
        cursor.execute("""
            DELETE FROM password_resets
            WHERE segredo = %s AND confirmado = TRUE AND expira_em > UTC_TIMESTAMP()
        """, (chave,))
        if cursor.rowcount != 1:
            return False
        cursor.execute("UPDATE users SET argon2_hash = %s WHERE id = %s",
                       (password_hasher.hash(senha), conta[0]))
        cursor.execute("DELETE FROM sessoes_jogador WHERE user_id = %s", (conta[0],))
        connection.commit()
    return True
