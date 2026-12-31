import json
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import app
from ATLAS.backend.models import CONTRACTS, DIRECTORY, CampaignState, MapViewport, Pin, WorldGeometry


class AtlasTests(unittest.TestCase):
    def test_shared_schemas(self):
        self.assertEqual(len(CONTRACTS), 7)
        for model in CONTRACTS:
            with self.subTest(model=model.__name__):
                path = DIRECTORY / f"{model.__name__}.schema.json"
                self.assertEqual(json.loads(path.read_text()), model.model_json_schema())

    def test_limits(self):
        for zoom in (0.25, 25):
            MapViewport(center={"x": 0, "y": 1}, zoom=zoom)
        for data in ({"zoom": 26}, {"zoom": 0}, {"center": {"x": -1, "y": 0}},
                     {"zoom": True}, {"zoom": float("nan")}, {"extra": 1}):
            with self.assertRaises(ValidationError):
                MapViewport(**data)
        with self.assertRaises(ValidationError):
            WorldGeometry(width=100)

    def test_public_geometry(self):
        client = TestClient(app)
        result = client.get("/app/atlas")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), WorldGeometry().model_dump())
        self.assertEqual(client.get("/", follow_redirects=False).status_code, 307)
        self.assertIn("/app/login", app.openapi()["paths"])

    def test_campaign_boundary(self):
        pin = Pin(id="p", campaign_id="a", revision=0, title="Secret", point={"x": 0, "y": 1})
        self.assertEqual(pin.visibility, "master")
        CampaignState(campaign_id="a", revision=0, pins=[pin])
        for campaign, pins in (("b", [pin]), ("a", [pin, pin])):
            with self.assertRaises(ValidationError):
                CampaignState(campaign_id=campaign, revision=0, pins=pins)
