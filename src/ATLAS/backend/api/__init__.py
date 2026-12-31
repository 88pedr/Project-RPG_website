from functools import lru_cache
from fastapi.responses import JSONResponse
from ..models import CanonicalIndex
from . import campaigns, tracker, pins, backups
from fastapi import APIRouter, Query, Response

from ..services.catalog import load, normalize
from ..models import WorldGeometry

router = APIRouter(prefix="/app/atlas", tags=["Atlas"])


@router.get("")
def geometry() -> WorldGeometry:
    return WorldGeometry()


@lru_cache(maxsize=1)
def full_catalog():
    index = load()
    places = {k: p.model_dump() for k, p in index.places.items() if not p.deprecated}
    return JSONResponse({**index.model_dump(exclude={"places"}), "places": places, "total": len(places)}).body


@router.get("/catalog", response_model=CanonicalIndex)
async def catalog(q: str = "", categoria: str | None = None, continente: str | None = None,
            limit: int | None = Query(None, ge=1), offset: int = Query(0, ge=0)):
    if not (q or categoria or continente or limit or offset):
        return Response(full_catalog(), media_type="application/json")
    index = load()
    term = normalize(q)
    matches = [(key, p) for key, p in index.places.items()
               if not p.deprecated
               and (not categoria or p.category == categoria)
               and (not continente or p.continent_id == continente)
               and term in normalize(" ".join([p.name, *p.aliases]))]
    page = matches[offset:offset + limit if limit else None]
    return {**index.model_dump(exclude={"places"}), "places": dict(page),
            "total": len(matches), "limit": limit, "offset": offset}
router.include_router(campaigns.router)
router.include_router(tracker.router)
router.include_router(pins.router)
router.include_router(backups.router)
router.include_router(pins.router, prefix="/campaigns/{campaign_id}")
