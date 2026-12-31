import hashlib
import json
from collections import defaultdict


from .catalog import COMMIT, OUTPUT, ROOT, CanonicalIndex

DATA = ROOT / "src/CORE/data"
NAMES = dict(central="Central", demon="Demônio", ceu="Céu", begaritt="Begaritt", millis="Millis")


def read_sources():
    import yaml

    manifest = json.loads((DATA / "manifest.json").read_text())
    files = manifest["files"]
    if manifest["commit"] != COMMIT or set(files) != {str(p.relative_to(DATA)) for p in DATA.rglob("*.yaml")}:
        raise ValueError("Manifesto divergente")
    records = defaultdict(list)
    for name, expected in files.items():
        raw = (DATA / name).read_bytes()
        if hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() != expected:
            raise ValueError(name)
        data = yaml.safe_load(raw)
        if name == "geography.yaml":
            records.update(data)
        else:
            volume, kind = name.split("/")
            for row in data or []:
                records[kind[:-5]].append(dict(row, volume=volume))
    return records


def inside(point, polygon):
    x, y = point
    result = False
    for (a, b), (c, d) in zip(polygon, polygon[1:] + polygon[:1]):
        if (b > y) != (d > y) and x < a + (y-b)*(c-a)/(d-b):
            result = not result
    return result


def build(records):
    groups = {}
    for kind in ("places", "areas", "characters", "territories", "chapters", "moments"):
        rows = records[kind]
        groups[kind] = {r["id"]: r for r in rows}
        if len(groups[kind]) != len(rows):
            raise ValueError(f"ID duplicado em {kind}")

    def require(kind, key):
        if key not in groups[kind]:
            raise ValueError(f"Referência inválida {kind}/{key}")

    for chapter in records["chapters"]:
        require("moments", chapter["moment"])
    for territory in records["territories"]:
        for key in territory.get("places", []):
            require("places", key)
    refs = defaultdict(set)
    for row in records["positions"] + records["placeStates"]:
        require("moments", row["from"])
        if "through" in row:
            require("moments", row["through"])
        if "revealed" in row:
            require("chapters", row["revealed"])
        if "character" in row:
            require("characters", row["character"])
            require({"area": "areas", "place": "places"}[row["target"]], row["geometry"])
            if row["target"] == "area":
                continue
            key = row["geometry"]
        else:
            key = row["place"]
            require("places", key)
        refs[key].add(row["volume"])
    polygons = {k: groups["areas"][("divine" if k == "ceu" else k)+"-continent"]["polygon"]
                for k in NAMES}
    places = {}
    for key, row in groups["places"].items():
        x, y = row["point"]
        regions = [k for k, poly in polygons.items() if inside((x, y), poly)]
        if not regions and key == "ogre-island":
            regions = [None]
        if len(regions) != 1:
            raise ValueError(f"Continente ambíguo para {key}")
        name = row["name"]["pt-BR"]
        places[key] = dict(name=name, aliases=sorted({key, row["name"]["en-US"]}-{name}),
                           point=dict(x=x, y=y), category=row["kind"], continent_id=regions[0],
                           lore=row["description"]["pt-BR"], volume_refs=sorted(refs[key]))
    if len(places) != len(records["places"]) or sum(map(len, records.values())) != 3312:
        raise ValueError("Contagem divergente")
    return CanonicalIndex(source_commit=COMMIT, continents=NAMES, places=places)


if __name__ == "__main__":
    records = read_sources()
    index = build(records)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "records.json").write_text(json.dumps(records, ensure_ascii=False))
    (OUTPUT / "index.json").write_text(index.model_dump_json(indent=2))
