"""Sessões autenticadas do jogador."""
import os
import re
import secrets
from threading import BoundedSemaphore

SESSION_READS = BoundedSemaphore(8)
from hashlib import sha256

from fastapi import APIRouter, HTTPException, Request, Response

from db import get_db_connection

COOKIE = "mushoko_sessao"
DURACAO = 8 * 3600
router = APIRouter(prefix="/app")


def migrar_sessoes(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessoes_jogador (
                token BINARY(32) PRIMARY KEY,
                user_id INT NOT NULL,
                expira_em DATETIME NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB
        """)


def chave_sessao(request):
    token = request.cookies.get(COOKIE, "")
    if re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        return sha256(token.encode("ascii")).digest()
    return None


def iniciar_sessao(connection, request: Request, response: Response, user_id: int):
    token = secrets.token_urlsafe(32)
    with connection.cursor() as cursor:
        anterior = chave_sessao(request)
        if anterior is not None:
            cursor.execute("DELETE FROM sessoes_jogador WHERE token = %s", (anterior,))
        cursor.execute("DELETE FROM sessoes_jogador WHERE user_id = %s AND expira_em <= UTC_TIMESTAMP()",
                       (user_id,))
        cursor.execute("""
            INSERT INTO sessoes_jogador (token, user_id, expira_em)
            VALUES (%s, %s, UTC_TIMESTAMP() + INTERVAL %s SECOND)
        """, (sha256(token.encode("ascii")).digest(), user_id, DURACAO))
        connection.commit()
    response.set_cookie(COOKIE, token, max_age=DURACAO, path="/app", httponly=True,
                        samesite="strict", secure=os.getenv("COOKIE_SEGURO", "1") != "0")
    response.headers["Cache-Control"] = "no-store"


def usuario_autenticado(request: Request) -> int:
    if hasattr(request.state, "atlas_user"):
        return request.state.atlas_user
    chave = chave_sessao(request)
    if chave is not None:
        with SESSION_READS, get_db_connection(session_read=True) as connection, connection.cursor() as cursor:
            cursor.execute("""
                SELECT user_id FROM sessoes_jogador
                WHERE token = %s AND expira_em > UTC_TIMESTAMP()
            """, (chave,))
            conta = cursor.fetchone()
            if conta is not None:
                return conta[0]
    raise HTTPException(401, "sessao_necessaria")


@router.post("/logout", status_code=204)
def sair(request: Request, response: Response):
    chave = chave_sessao(request)
    if chave is not None:
        with get_db_connection() as connection, connection.cursor() as cursor:
            cursor.execute("DELETE FROM sessoes_jogador WHERE token = %s", (chave,))
            connection.commit()
    response.delete_cookie(COOKIE, path="/app", httponly=True, samesite="strict",
                           secure=os.getenv("COOKIE_SEGURO", "1") != "0")
    response.headers["Cache-Control"] = "no-store"
