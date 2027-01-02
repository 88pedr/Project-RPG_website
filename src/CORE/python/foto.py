"""Fotos do jogador com formato e dimensões controlados pelo servidor."""
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from db import get_db_connection
from sessao import usuario_autenticado

router = APIRouter(prefix="/app")
LIMITE_BYTES = 2 * 1024 * 1024
FORMATOS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}


def migrar_fotos(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fotos_personagem (
                user_id INT PRIMARY KEY,
                imagem MEDIUMBLOB NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB
        """)


def normalizar_foto(dados, formato):
    try:
        with Image.open(BytesIO(dados), formats=(formato,)) as imagem:
            if imagem.width * imagem.height > 16_000_000 or getattr(imagem, "is_animated", False):
                raise HTTPException(422, "foto_invalida")
            retrato = ImageOps.exif_transpose(imagem)
            retrato.thumbnail((512, 512), Image.Resampling.LANCZOS)
            saida = BytesIO()
            retrato.convert("RGB").save(saida, "JPEG", quality=86)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "foto_invalida") from None
    return saida.getvalue()


def processar_foto(dados, formato, user_id):
    foto = normalizar_foto(dados, formato)
    with get_db_connection() as connection, connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO fotos_personagem (user_id, imagem) VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE imagem = %s
        """, (user_id, foto, foto))
        connection.commit()


@router.put("/foto", status_code=204)
async def salvar_foto(request: Request, user_id: int = Depends(usuario_autenticado)):
    formato = FORMATOS.get(request.headers.get("content-type", "").lower())
    if formato is None:
        raise HTTPException(415, "foto_formato")
    dados = bytearray()
    async for trecho in request.stream():
        if len(trecho) > LIMITE_BYTES - len(dados):
            raise HTTPException(413, "foto_tamanho")
        dados.extend(trecho)
    await run_in_threadpool(processar_foto, dados, formato, user_id)
    return Response(status_code=204, headers={"Cache-Control": "private, no-store"})


@router.get("/foto")
def ler_foto(user_id: int = Depends(usuario_autenticado)):
    with get_db_connection() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT imagem FROM fotos_personagem WHERE user_id = %s", (user_id,))
        foto = cursor.fetchone()
    if foto is None:
        return Response(status_code=404, headers={"Cache-Control": "private, no-store"})
    return Response(content=foto[0], media_type="image/jpeg",
                    headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})
