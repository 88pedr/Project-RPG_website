import json
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import ValidationError
from sessao import usuario_autenticado

from .. import storage
from ..auth import master, membership
from ..services.catalog import load
from .campaigns import commit
from .pins import check_pin

router = APIRouter()


def path(key):
    return storage.DIRECTORY / f"{key}.backup.json"


@router.post("/backup", status_code=201)
def backup(state=Depends(master)):
    key = uuid4()
    data = state.model_dump()
    checksum = storage.digest(data)
    storage.atomic(path(key), json.dumps(dict(data=data, sha256=checksum)).encode())
    return {"id": key, "sha256": checksum}


def validate(archive):
    try:
        data = archive["data"]
        if archive["sha256"] != storage.digest(data) or data["schema_version"] != 1:
            raise ValueError()
        UUID(data["campaign_id"])
        return storage.Campaign.model_validate(data)
    except (KeyError, TypeError, AttributeError, ValidationError, ValueError):
        raise HTTPException(422, "Backup inválido")


@router.get("/backup/{key}/download")
def download(key: UUID, response: Response, user: int = Depends(usuario_autenticado)):
    try:
        archive = json.loads(path(key).read_bytes())
    except FileNotFoundError:
        raise HTTPException(404, "Backup inexistente")
    except ValueError:
        raise HTTPException(422, "Backup inválido")
    saved = validate(archive)
    _, role = membership(UUID(saved.campaign_id), user)
    if role != "mestre" or saved.master != user:
        raise HTTPException(403, "Somente mestre")
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Content-Disposition"] = f'attachment; filename="{key}.json"'
    return archive


@router.post("/restore")
def restore(archive: dict, state=Depends(master)):
    saved = validate(archive)
    if saved.campaign_id != state.campaign_id or saved.master != state.master:
        raise HTTPException(422, "Campanha divergente")
    for pin in saved.pins:
        check_pin(pin, state)
    catalog = load()
    if any(loc.continent_id not in catalog.continents for loc in saved.locations.values()):
        raise HTTPException(422, "Continente desconhecido")
    if saved.party:
        key = saved.party.location_id or saved.party.place_id
        if key and key not in saved.locations and key not in catalog.places:
            raise HTTPException(422, "Localidade desconhecida")
    # O arquivo nunca concede acesso a usuários removidos.
    return commit(saved.model_copy(update={"players": state.players, "revision": state.revision}))
