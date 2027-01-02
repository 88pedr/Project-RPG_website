from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ..schemas import CharacterSheet, Ruleset
from .http import create_router
from .persistence import SheetError, SheetStore

ROOT = Path(__file__).resolve().parents[3]
SEEDS = ROOT / "data/rulesets"


class PersistenceTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        ruleset = Ruleset.model_validate_json((SEEDS / "mushoku_default.json").read_bytes())
        self.store = SheetStore(self.directory, SEEDS, ruleset, {"roa", "sharia"})
        self.path = self.directory / "sword_guild.json"
        self.seed = self.store.load_sheet("sword_guild")
        self.sheet = CharacterSheet.model_validate(self.seed["sheet"])

    def test_round_trip_and_atomic_failure(self):
        self.assertIsNone(self.seed["revision"])
        first = self.store.save_sheet(self.sheet, None)
        original = self.path.read_bytes()
        self.sheet.name = "Dario II"
        with patch("src.sheet.core.persistence.os.replace", side_effect=OSError):
            with self.assertRaisesRegex(SheetError, "Falha"):
                self.store.save_sheet(self.sheet, first["revision"])
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.directory.iterdir()), [self.path])
        updated = self.store.save_sheet(self.sheet, first["revision"])
        self.assertEqual(self.store.load_sheet(self.sheet.id), updated)
        imported = self.store.import_sheet(self.store.export_sheet(self.sheet.id))
        self.assertEqual(imported["sheet"], updated["sheet"])
        self.assertIsNone(imported["revision"])

    def test_corrupt_file_is_preserved(self):
        self.path.write_bytes(b"{bad")
        for operation in (lambda: self.store.load_sheet(self.sheet.id),
                          lambda: self.store.save_sheet(self.sheet, None)):
            with self.assertRaises(SheetError) as result:
                operation()
            self.assertEqual(result.exception.code, "corrupt_file")
        self.assertEqual(self.path.read_bytes(), b"{bad")

    def test_concurrent_creation_has_one_winner(self):
        def create(_):
            try:
                self.store.save_sheet(self.sheet, None)
                return "saved"
            except SheetError as exc:
                return exc.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(create, range(2)), ["saved", "revision_conflict"])

    def test_http_contract(self):
        origin = "http://127.0.0.1:8100"
        app = FastAPI()
        app.include_router(create_router(self.store, origin))
        client = TestClient(app, base_url=origin)
        path = "/demo/api/sheets/sword_guild"
        payload = dict(sheet=self.seed["sheet"], expected_revision=None)
        self.assertEqual(client.get(path).json(), self.seed)
        self.assertEqual(client.put(path, json=payload).status_code, 403)
        headers = {"Origin": origin}
        preview = client.post("/demo/api/import", json=payload["sheet"], headers=headers)
        self.assertEqual(preview.json(), self.seed)
        self.assertFalse(self.path.exists())
        self.assertEqual(client.put(path, json=payload, headers=headers).status_code, 200)
        self.assertEqual(client.put(path, json=payload, headers=headers).status_code, 409)
        self.assertEqual(json.loads(client.get(path + "/export").content), self.seed["sheet"])

    def test_bonuses_load_and_zero_override(self):
        self.sheet.equipment[0].weight = 3
        self.sheet.equipment[0].quantity = 2
        self.sheet.equipment[0].attribute_bonuses = {"agi": 2}
        self.sheet.traits[0].attribute_bonuses = {"agi": 1}
        self.store.ruleset.derived["initiative"].load_coefficient = -1
        resolved = self.store.import_sheet(self.sheet.model_dump_json().encode())["resolved"]
        self.assertEqual(resolved["attributes"]["agi"], 10)
        self.assertEqual(resolved["derived"]["initiative"], 9)
        self.sheet.attributes[1].manual_override = 0
        resolved = self.store.import_sheet(self.sheet.model_dump_json().encode())["resolved"]
        self.assertEqual(resolved["attributes"]["agi"], 0)
        self.assertEqual(resolved["derived"]["initiative"], 0)

    def test_structured_fields_survive_export_and_import(self):
        for sheet_id in ("sword_guild", "ranoa_student"):
            with self.subTest(sheet_id=sheet_id):
                original = self.store.load_sheet(sheet_id)["sheet"]
                sheet = CharacterSheet.model_validate(original)
                self.assertIsNotNone(sheet.alias)
                self.assertTrue(sheet.abilities[0].formula)
                self.assertTrue(sheet.equipment[0].costs)
                saved = self.store.save_sheet(sheet, None)
                self.assertEqual(self.store.load_sheet(sheet_id), saved)
                self.assertEqual(self.store.import_sheet(self.store.export_sheet(sheet_id))["sheet"], original)

    def test_optional_fields_and_unknown_references(self):
        data = self.seed["sheet"]
        for field in ("alias", "race", "age", "origin"):
            data.pop(field)
        for item in [*data["equipment"], *data["abilities"]]:
            item.pop("formula")
            item.pop("tier_id")
        data["equipment"][0].pop("costs")
        self.assertIsNone(self.store.import_sheet(json.dumps(data).encode())["sheet"]["alias"])
        for entry, field, invalid in (
            (data["equipment"][0], "tier_id", "unknown"),
            (data["equipment"][0], "costs", {"unknown": 1}),
            (data["abilities"][0], "formula", {"base": 2}),
        ):
            with self.subTest(field=field):
                entry[field] = invalid
                with self.assertRaises(SheetError) as result:
                    self.store.import_sheet(json.dumps(data).encode())
                self.assertEqual(result.exception.code, "invalid_sheet")
                del entry[field]
