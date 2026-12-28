"""Catálogo editável da interface, com carga inicial a partir do JSON."""
import json
import logging
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError

router = APIRouter(prefix="/app")
logger = logging.getLogger(__name__)
IDIOMA = "pt-BR"
ARQUIVO = Path(__file__).resolve().parents[2] / "APP" / f"{IDIOMA}.json"


class Catalogo:
    def __init__(self, uri):
        self.inicial = json.loads(ARQUIVO.read_text(encoding="utf-8"))["textos"]
        self.cliente = MongoClient(uri, timeoutMS=1500)
        self.colecao = self.cliente[os.getenv("MONGO_DATABASE", "mushoko")]["catalogos"]

    def carregar(self):
        filtro = {"_id": IDIOMA}
        documento = self.colecao.find_one(filtro)
        if documento is None:
            self.colecao.update_one(
                filtro,
                {"$setOnInsert": {"idioma": IDIOMA, "textos": self.inicial}},
                upsert=True,
            )
            documento = self.colecao.find_one(filtro)
        if documento is None or not isinstance(documento.get("textos"), dict):
            raise ValueError("Catálogo inválido")
        if self.inicial.keys() - documento["textos"].keys():
            # O Mongo faz a união atomicamente. As edições existentes ganham prioridade.
            atualizado = self.colecao.find_one_and_update(
                filtro,
                [{"$set": {"textos": {"$mergeObjects": [
                    {"$literal": self.inicial}, "$textos",
                ]}}}],
                return_document=ReturnDocument.AFTER,
            )
            if atualizado is not None:
                documento = atualizado
        editados = {chave: texto for chave, texto in documento["textos"].items()
                    if isinstance(texto, str)}
        return {"idioma": IDIOMA, "textos": self.inicial | editados}

    def fechar(self):
        self.cliente.close()


def inicializar():
    uri = os.getenv("MONGO_URI")
    if not uri:
        return None
    catalogo = Catalogo(uri)
    try:
        catalogo.carregar()
    except (PyMongoError, ValueError):
        logger.warning("Catálogo indisponível na inicialização.")
    return catalogo


@router.get("/textos")
def listar_textos(request: Request, response: Response):
    catalogo = request.app.state.catalogo
    if catalogo is not None:
        try:
            textos = catalogo.carregar()
        except (PyMongoError, ValueError):
            logger.warning("Não foi possível ler o catálogo.")
        else:
            response.headers["Cache-Control"] = "no-store"
            return textos
    raise HTTPException(status_code=503, detail="catalogo_indisponivel",
                        headers={"Cache-Control": "no-store"})
