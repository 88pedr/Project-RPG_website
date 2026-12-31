from fastapi import APIRouter

from ..models import WorldGeometry

router = APIRouter(prefix="/app/atlas", tags=["Atlas"])


@router.get("")
def geometry() -> WorldGeometry:
    return WorldGeometry()
