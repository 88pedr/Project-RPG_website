import json

from . import CONTRACTS, DIRECTORY

for model in CONTRACTS:
    schema = json.dumps(model.model_json_schema(), indent=2, ensure_ascii=False)
    (DIRECTORY / f"{model.__name__}.schema.json").write_text(schema + "\n", encoding="utf-8")
