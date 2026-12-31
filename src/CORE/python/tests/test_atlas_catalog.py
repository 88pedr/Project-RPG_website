import unittest
from fastapi.testclient import TestClient
from main import app
from ATLAS.backend.services.catalog import migrate


class CatalogTests(unittest.TestCase):
    def test_filters(self):
        client = TestClient(app)
        url = "/app/atlas/catalog"
        data = client.get(url).json()
        self.assertEqual(len(data["places"]), 55)
        self.assertEqual(len(data["continents"]), 5)
        page = client.get(url, params=dict(q="Shária", continente="central",
                                           categoria="city", limit=1)).json()
        self.assertIn("sharia", page["places"])
        self.assertEqual(client.get(url+"?offset=55").json()["places"], {})
        self.assertEqual(client.get(url+"?limit=0").status_code, 422)

    def test_migration(self):
        self.assertEqual(migrate({"schema_version": 0, "places": {"x": {}}})["places"]["x"]["deprecated"], False)
        with self.assertRaises(ValueError):
            migrate({"schema_version": 2})

    def test_integrity(self):
        import json
        from ATLAS.backend.services.catalog import OUTPUT, load, CanonicalIndex
        from ATLAS.backend.services.import_catalog import build

        records = json.loads((OUTPUT / "records.json").read_text())
        self.assertEqual(build(records), load())
        records["places"].append(records["places"][0])
        with self.assertRaisesRegex(ValueError, "duplicado"):
            build(records)
        records["places"].pop()
        records["positions"][0]["geometry"] = "missing"
        with self.assertRaisesRegex(ValueError, "Referência"):
            build(records)
        data = load().model_dump()
        data["places"]["sharia"].update(deprecated=True, substituto_id="missing")
        with self.assertRaisesRegex(ValueError, "Substituto"):
            CanonicalIndex.model_validate(data)
