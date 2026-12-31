import fcntl
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from pydantic import Field

from ..models import CampaignState
from ..services.catalog import ROOT

DIRECTORY = ROOT / "storage/atlas/campaigns"


class Campaign(CampaignState):
    revision: int = Field(default=0, ge=0)
    master: int
    players: list[int] = Field(default_factory=list)
    notes: dict[str, str] = Field(default_factory=dict)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def read(key: UUID):
    data = json.loads((DIRECTORY / f"{key}.json").read_bytes())
    if not isinstance(data, dict) or data.pop("sha256", None) != digest(data):
        raise ValueError("Integridade inválida")
    state = Campaign.model_validate(data)
    if state.campaign_id != str(key):
        raise ValueError("Campanha divergente")
    return state


def atomic(path: Path, raw: bytes):
    with NamedTemporaryFile(dir=DIRECTORY, delete=False) as temp:
        try:
            temp.write(raw)
            temp.flush()
            os.fsync(temp.fileno())
            os.replace(temp.name, path)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    sync_directory()


def sync_directory():
    fd = os.open(DIRECTORY, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def save(state):
    DIRECTORY.mkdir(parents=True, exist_ok=True, mode=0o700)
    key = UUID(state.campaign_id)
    path = DIRECTORY / f"{key}.json"
    if path.exists():
        read(key)
        # O arquivo anterior já foi sincronizado e nunca é alterado in-place.
        link = DIRECTORY / f".{uuid4()}.previous"
        os.link(path, link)
        try:
            os.replace(link, path.with_suffix(".bak"))
        finally:
            link.unlink(missing_ok=True)
        sync_directory()
    data = state.model_dump()
    atomic(path, json.dumps(dict(data, sha256=digest(data))).encode())


@contextmanager
def locked(key: UUID):
    DIRECTORY.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (DIRECTORY / f"{key}.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
