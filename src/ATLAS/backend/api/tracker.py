from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sessao import usuario_autenticado

from ..auth import master, membership
from ..models import Identifier, Location, LocationInput, Model, PartyPosition, Point
from ..services.catalog import load
from .campaigns import commit

router = APIRouter(prefix="/campaigns/{campaign_id}")


def member(campaign_id: UUID, response: Response, user: int = Depends(usuario_autenticado)):
    response.headers["Cache-Control"] = "private, no-store"
    return membership(campaign_id, user)


def existing(state, key, version=None):
    location = state.locations.get(key)
    if location is None:
        raise HTTPException(404, "Localidade inexistente")
    if version is not None and location.version != version:
        raise HTTPException(409, "Versão desatualizada")
    return location


@router.get("/locations")
def locations(access=Depends(member)):
    return access[0].locations


@router.get("/locations/{key}")
def location(key: str, access=Depends(member)):
    return existing(access[0], key)


def store(state, body, key, version):
    if body.continent_id not in load().continents:
        raise HTTPException(422, "Continente desconhecido")
    record = Location(**body.model_dump(), id=key, version=version)
    state.locations[key] = record
    commit(state)
    return record


@router.post("/locations", status_code=201)
def create_location(body: LocationInput, state=Depends(master)):
    return store(state, body, str(uuid4()), 1)


@router.put("/locations/{key}")
def replace_location(key: str, body: LocationInput, version: int = Query(ge=1), state=Depends(master)):
    existing(state, key, version)
    return store(state, body, key, version + 1)


@router.delete("/locations/{key}", status_code=204)
def remove_location(key: str, version: int = Query(ge=1), state=Depends(master)):
    existing(state, key, version)
    if state.party and key in (state.party.location_id, state.party.place_id):
        raise HTTPException(409, "Mova o grupo antes de excluir a localidade")
    del state.locations[key]
    commit(state)


class Move(Model):
    location_id: Identifier | None = None
    point: Point | None = None


@router.post("/party/move")
def move(body: Move, state=Depends(master)):
    if (body.location_id is None) == (body.point is None):
        raise HTTPException(422, "Informe location_id ou point")
    point, name = body.point, None
    if body.location_id:
        place = state.locations.get(body.location_id) or load().places.get(body.location_id)
        if not place or getattr(place, "deprecated", False):
            raise HTTPException(404, "Localidade indisponível")
        if not place.point:
            raise HTTPException(422, "Localidade sem coordenadas")
        point, name = place.point, place.name
    position = PartyPosition(campaign_id=state.campaign_id, revision=state.revision + 1,
                             location_id=body.location_id, place_id=body.location_id,
                             location_name=name, point=point, mover_id=state.master,
                             timestamp=datetime.now(UTC).isoformat())
    updated = state.model_copy(update={"party": position, "history": [*state.history, position]})
    commit(updated)
    return position


def visible(position, role):
    return position.model_dump(exclude={"mover_id"} if role == "jogador" else set())


@router.get("/party")
def current(access=Depends(member)):
    state, role = access
    return visible(state.party, role) if state.party else None


@router.get("/party/history")
def history(access=Depends(member)):
    state, role = access
    return [visible(pos, role) for pos in state.history]
