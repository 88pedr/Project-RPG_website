import json
from functools import lru_cache
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from db import get_db_connection
from sessao import usuario_autenticado
from .. import storage
from ..auth import master, membership
from ..services.catalog import OUTPUT, load

router = APIRouter()


class Invite(BaseModel):
    email: str = Field(min_length=3, max_length=255)


class Note(BaseModel):
    text: str = Field(max_length=20000)


def commit(state):
    updated = state.model_copy(update={"revision": state.revision + 1})
    storage.save(updated)
    return {"revision": updated.revision}


@router.post("/campaigns", status_code=201)
def create(user: int = Depends(usuario_autenticado)):
    key = uuid4()
    with storage.locked(key):
        storage.save(storage.Campaign(campaign_id=str(key), master=user))
    return {"campaign_id": key, "role": "mestre", "revision": 0}


@router.get("/campaigns/{campaign_id}")
def campaign(campaign_id: UUID, response: Response, user: int = Depends(usuario_autenticado)):
    response.headers["Cache-Control"] = "private, no-store"
    state, role = membership(campaign_id, user)
    data = state.model_dump(exclude={"master", "players", "notes", "pins", "history"})
    if role == "jogador" and data["party"]:
        data["party"].pop("mover_id", None)
    data["role"] = role
    data["history"] = [pos.model_dump(exclude={"mover_id"} if role == "jogador" else set())
                       for pos in state.history[:-1]]
    data["pins"] = [p for p in state.pins if p.visible_to(user, role)]
    if role == "mestre":
        data["notes"] = state.notes
        data["players"] = state.players
    return data


@router.post("/campaigns/{campaign_id}/players")
def invite(body: Invite, state=Depends(master)):
    with get_db_connection() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE email=%s", (body.email.strip(),))
        row = cursor.fetchone()
    if not row:
        raise HTTPException(404, "Conta inexistente")
    if row[0] == state.master or row[0] in state.players:
        raise HTTPException(409, "Participante existente")
    state.players.append(row[0])
    return commit(state)


@lru_cache(maxsize=1)
def cards():
    records = json.loads((OUTPUT / "records.json").read_bytes())
    result = {k: dict(id=k, **v.model_dump()) for k, v in load().places.items()}
    volumes = {}
    for position in records["positions"]:
        volumes.setdefault(position["character"], set()).add(position["volume"])
    for kind in ("characters", "territories", "chapters", "moments"):
        for row in records[kind]:
            key = row["id"]
            names = row.get("name") or row.get("title") or {}
            name = names.get("pt-BR") or key
            card = dict(id=key, name=name, category=kind, continent_id=None,
                        aliases=[n for n in [names.get("en-US")] if n and n != name],
                        lore=row.get("description", {}).get("pt-BR", ""),
                        volume_refs=[row["volume"]] if "volume" in row else [])
            if kind == "characters":
                card["volume_refs"] = sorted(volumes.get(key, ()))
            result[f"{kind}:{key}"] = dict(card, id=f"{kind}:{key}")
            result.setdefault(key, card)
    return result


def card_for(key):
    if key not in cards():
        raise HTTPException(404, "Registro inexistente")
    return cards()[key]


@router.get("/catalog/{key}")
def detail(key: str, request: Request, response: Response, campaign_id: UUID | None = None):
    card = card_for(key).copy()
    if campaign_id is not None:
        response.headers["Cache-Control"] = "private, no-store"
        state, role = membership(campaign_id, usuario_autenticado(request))
        card["role"] = role
        card["campaign_id"] = str(campaign_id)
        if role == "mestre":
            card["master_notes"] = state.notes.get(key, "")
    if key in load().places and Path(key).name == key:
        images = Path(__file__).resolve().parents[2] / "web" / "cities"
        for suffix in (".webp", ".jpg", ".png"):
            image = images / (key + suffix)
            if image.is_file():
                card["image"] = "/app/atlas/cities/" + image.name
                break
    return card


@router.put("/campaigns/{campaign_id}/notes/{key}")
def annotate(key: str, body: Note, state=Depends(master)):
    card_for(key)
    state.notes[key] = body.text
    return commit(state)


@router.delete("/campaigns/{campaign_id}/notes/{key}")
def remove_note(key: str, state=Depends(master)):
    if state.notes.pop(key, None) is None:
        raise HTTPException(404, "Nota inexistente")
    return commit(state)
