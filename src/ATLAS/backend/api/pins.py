from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sessao import usuario_autenticado

from ..auth import master, membership
from ..models import Pin, PinCreate
from ..services.catalog import load
from .campaigns import commit

router = APIRouter(prefix="/pins")


def check_pin(pin, state):
    if pin.continent_id is not None and pin.continent_id not in load().continents:
        raise HTTPException(422, "Continente desconhecido")
    if pin.visibility == "jogador" and pin.owner_id not in state.players:
        raise HTTPException(422, "Selecione um jogador da campanha")
    if pin.owner_id is not None and pin.owner_id not in [state.master, *state.players]:
        raise HTTPException(422, "Autor desconhecido")


def visible(campaign_id: UUID, response: Response, user: int = Depends(usuario_autenticado)):
    response.headers["Cache-Control"] = "private, no-store"
    state, role = membership(campaign_id, user)
    return [p for p in state.pins if p.visible_to(user, role)]


def find(items, key):
    for pin in items:
        if pin.id == key:
            return pin
    raise HTTPException(404, "Pin inexistente")


@router.get("")
def listing(categoria: str | None = None, continente: str | None = None,
            visibilidade: str | None = None, limit: int = Query(100, ge=1),
            offset: int = Query(0, ge=0), items=Depends(visible)):
    matches = [p for p in items if (not categoria or p.category == categoria)
               and (not continente or p.continent_id == continente)
               and (not visibilidade or p.visibility == visibilidade)]
    return dict(items=matches[offset:offset+limit], total=len(matches), limit=limit, offset=offset)


@router.get("/{key}")
def detail(key: str, items=Depends(visible)):
    return find(items, key)


def record(body, state, key):
    if body.visibility == "jogador" and body.owner_id is None and len(state.players) == 1:
        body = body.model_copy(update={"owner_id": state.players[0]})
    check_pin(body, state)
    return Pin(**body.model_dump(), id=key, campaign_id=state.campaign_id,
               revision=state.revision + 1)


@router.post("", status_code=201)
def create(body: PinCreate, state=Depends(master)):
    pin = record(body, state, str(uuid4()))
    state.pins.append(pin)
    commit(state)
    return pin


@router.put("/{key}")
def replace(key: str, body: PinCreate, state=Depends(master)):
    old = find(state.pins, key)
    pin = record(body, state, key)
    state.pins[state.pins.index(old)] = pin
    commit(state)
    return pin


@router.delete("/{key}", status_code=204)
def delete(key: str, state=Depends(master)):
    state.pins.remove(find(state.pins, key))
    commit(state)
