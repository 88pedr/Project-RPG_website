import unittest
from uuid import uuid4
from fastapi.testclient import TestClient
from main import app
from ATLAS.backend.models import CanonicalIndex, WorldGeometry
from ATLAS.backend.services.catalog import migrate


class Security(unittest.TestCase):
    def test_headers_origin_and_identity(self):
        client = TestClient(app, base_url="https://testserver")
        path = "/app/atlas/campaigns/" + str(uuid4())
        result = client.get(path, headers={"X-Role":"mestre"})
        self.assertEqual(result.status_code, 401)
        self.assertEqual(result.headers["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", result.headers["Content-Security-Policy"])
        self.assertIn("max-age=", result.headers["Strict-Transport-Security"])
        blocked = client.post("/app/atlas/campaigns", headers={"Origin":"https://other.test"})
        self.assertEqual(blocked.status_code, 403)
        self.assertNotIn("access-control-allow-origin", blocked.headers)

    def test_limits(self):
        client = TestClient(app, client=("192.0.2.9", 9000))
        for _ in range(100):
            self.assertEqual(client.get("/app/atlas").status_code, 200)
        self.assertEqual(client.get("/app/atlas").status_code, 429)

    def test_contracts(self):
        paths = app.openapi()["paths"]
        client = TestClient(app)
        for path in ("/app/atlas", "/app/atlas/catalog"):
            result = client.get(path)
            self.assertIn(str(result.status_code), paths[path]["get"]["responses"])
            self.assertEqual(result.json()["geometry_id"], "world-v1")
            model = WorldGeometry if path.endswith("atlas") else CanonicalIndex
            schema = paths[path]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
            self.assertTrue(schema["$ref"].endswith("/"+model.__name__))
            model.model_validate(result.json())
        for value in ["O'Reilly", "<b>texto</b>"]:
            self.assertEqual(client.get("/app/atlas/catalog", params={"q":value}).json()["total"], 0)
        data = {"schema_version":0,"places":{"foo":{}}}
        first = migrate(data)
        import copy
        snapshot = copy.deepcopy(first)
        self.assertEqual(migrate(first), snapshot)
