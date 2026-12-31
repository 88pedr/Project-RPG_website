from uuid import UUID

from fastapi import Depends, HTTPException
from sessao import usuario_autenticado

from .. import storage


def membership(campaign_id: UUID, user: int):
    try:
        state = storage.read(campaign_id)
    except FileNotFoundError:
        raise HTTPException(404, "Campanha inexistente")
    except ValueError:
        raise HTTPException(503, "Campanha inválida")
    if user == state.master:
        return state, "mestre"
    if user in state.players:
        return state, "jogador"
    raise HTTPException(403, "Sem acesso")


def master(campaign_id: UUID, user: int = Depends(usuario_autenticado)):
    if not (storage.DIRECTORY / f"{campaign_id}.json").is_file():
        raise HTTPException(404, "Campanha inexistente")
    with storage.locked(campaign_id):
        state, role = membership(campaign_id, user)
        if role != "mestre":
            raise HTTPException(403, "Somente mestre")
        yield state
