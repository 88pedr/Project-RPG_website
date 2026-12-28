"""Ficha do personagem. O nome permanece na tabela de contas."""
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

from db import get_db_connection
from sessao import usuario_autenticado

router = APIRouter(prefix="/app")
CAMINHO = Path(__file__).resolve().parents[2] / "APP" / "ficha-campos.json"
GRUPOS = json.loads(CAMINHO.read_text(encoding="utf-8"))
CAMPOS = {chave: tipo for grupo in GRUPOS.values() for chave, tipo in grupo.items()}
RANKS = {"sem_rank", "iniciante", "intermediario", "avancado", "santo", "rei", "imperador", "deus"}


class EdicaoFicha(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome_personagem: str = Field(max_length=80)
    campos: dict = Field(max_length=len(CAMPOS))


def migrar_fichas(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fichas_personagem (
                user_id INT PRIMARY KEY,
                dados JSON NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB
        """)


def padrao(tipo):
    if tipo == "par":
        return {"atual": 0, "maximo": 0}
    return "sem_rank" if tipo == "rank" else ""


def validar_campos(dados):
    if dados.keys() - CAMPOS.keys():
        raise HTTPException(422, "campo_desconhecido")
    resultado = {}
    for chave, tipo in CAMPOS.items():
        valor = dados.get(chave, padrao(tipo))
        if tipo == "par":
            if (not isinstance(valor, dict) or valor.keys() != {"atual", "maximo"} or
                any(type(n) is not int or not 0 <= n <= 10**6 for n in valor.values()) or
                valor["atual"] > valor["maximo"]):
                raise HTTPException(422, "recurso_invalido")
        elif not isinstance(valor, str) or (tipo == "rank" and valor not in RANKS) or (
            tipo in {"texto", "longo"} and len(valor) > (2000 if tipo == "longo" else 200)
        ):
            raise HTTPException(422, "campo_invalido")
        resultado[chave] = valor
    return resultado


@router.get("/ficha")
def ler_ficha(response: Response, user_id: int = Depends(usuario_autenticado)):
    with get_db_connection() as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT u.nome_personagem, f.dados, p.user_id IS NOT NULL
            FROM users u LEFT JOIN fichas_personagem f ON u.id = f.user_id
            LEFT JOIN fotos_personagem p ON u.id = p.user_id
            WHERE u.id = %s
        """, (user_id,))
        conta = cursor.fetchone()
    if conta is None:
        raise HTTPException(401, "sessao_necessaria")
    nome, dados, foto = conta
    campos = {chave: padrao(tipo) for chave, tipo in CAMPOS.items()}
    if dados:
        campos.update(json.loads(dados))
    response.headers["Cache-Control"] = "private, no-store"
    return {"nome_personagem": nome or "", "nivel": 0, "campos": campos, "tem_foto": bool(foto)}


@router.put("/ficha")
def salvar_ficha(payload: EdicaoFicha, response: Response, user_id: int = Depends(usuario_autenticado)):
    nome = payload.nome_personagem.strip()
    if not nome or '@' in nome or not nome.isprintable():
        raise HTTPException(422, "nome_invalido")
    campos = validar_campos(payload.campos)
    with get_db_connection() as connection, connection.cursor() as cursor:
        cursor.execute("UPDATE users SET nome_personagem = %s WHERE id = %s", (nome, user_id))
        dados = json.dumps(campos, ensure_ascii=False)
        cursor.execute("""
            INSERT INTO fichas_personagem (user_id, dados) VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE dados = %s
        """, (user_id, dados, dados))
        connection.commit()
    return ler_ficha(response, user_id)
