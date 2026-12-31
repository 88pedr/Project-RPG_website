import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from ..models import CanonicalIndex

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = ROOT / "storage/atlas/catalog"
COMMIT = "01528b5bb957630a11500d0f3089af559c9df64f"


def migrate(data):
    if data.get("schema_version") == 0:
        for place in data["places"].values():
            place.setdefault("deprecated", False)
            place.setdefault("substituto_id", None)
        data["schema_version"] = 1
    if data.get("schema_version") != 1:
        raise ValueError("Versão desconhecida")
    return data


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if not unicodedata.combining(c)).strip()


@lru_cache(maxsize=1)
def load():
    index = CanonicalIndex.model_validate(migrate(json.loads((OUTPUT / "index.json").read_text())))
    if index.source_commit != COMMIT:
        raise ValueError("Origem divergente")
    return index
