import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from main import app
from db import get_db_connection, init_db
from sessao import migrar_sessoes
from recuperacao import migrar_contas
from ATLAS.backend import storage


class CampaignTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        override = patch.object(storage, "DIRECTORY", self.folder)
        override.start()
        self.addCleanup(override.stop)

    def test_public_cards(self):
        client = TestClient(app)
        for key in ("characters:laws", "territories:asura-kingdom", "moments:rudeus-born", "chapters:v1-01"):
            card = client.get("/app/atlas/catalog/" + key).json()
            self.assertEqual(card["id"], key)
            self.assertNotIn("master_notes", card)

    def test_integrity(self):
        key = uuid4()
        storage.save(storage.Campaign(campaign_id=str(key), master=1))
        path = self.folder / f"{key}.json"
        original = path.read_bytes()
        storage.save(storage.read(key).model_copy(update={"revision": 1}))
        self.assertEqual(path.with_suffix(".bak").read_bytes(), original)
        path.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            storage.read(key)

    @unittest.skipUnless(os.getenv("MUSHOKO_TEST_MYSQL") == "1" and
                         os.getenv("DB_HOST") == "127.0.0.1", "MySQL descartável")
    def test_two_accounts(self):
        with get_db_connection() as conn:
            init_db(conn)
            migrar_contas(conn)
            migrar_sessoes(conn)
        master, player = [TestClient(app, base_url="https://testserver") for _ in range(2)]
        for client in (master, player):
            email = f"{uuid4()}@example.test"
            payload = dict(email=email, password=uuid4().hex)
            self.assertEqual(client.post("/app/register", json=payload).status_code, 201)
            self.assertEqual(client.post("/app/login", json=payload).status_code, 200)
        root = "/app/atlas/campaigns"
        key = master.post(root).json()["campaign_id"]
        url = f"{root}/{key}"
        self.assertEqual(player.get(url).status_code, 403)
        self.assertEqual(master.post(url+"/players", json={"email": email}).status_code, 200)
        note = url+"/notes/sharia"
        detail = "/app/atlas/catalog/sharia?campaign_id="+key
        self.assertEqual(master.put(note, json={"text": "segredo"}).status_code, 200)
        self.assertEqual(master.get(detail).json()["master_notes"], "segredo")
        self.assertEqual(player.get(url).json()["role"], "jogador")
        for path in (detail, url):
            self.assertNotIn("segredo", player.get(path).text)
        self.assertEqual(player.get(detail).status_code, 200)
        self.assertEqual(player.put(note, json={"text":"x"}).status_code, 403)
        self.assertEqual(player.delete(note).status_code, 403)
        self.assertEqual(player.post(url+"/players", json={"email": email}).status_code, 403)
        self.assertEqual(TestClient(app).get(url).status_code, 401)
        locations = url + "/locations"
        party = url + "/party"
        body = dict(name="Porto", continent_id="central", point={"x": .1, "y": .4})
        self.assertEqual(player.post(locations, json=body).status_code, 403)
        self.assertEqual(master.post(locations, json=dict(body, continent_id="invalid")).status_code, 422)
        created = master.post(locations, json=body)
        self.assertEqual(created.status_code, 201)
        location = created.json()["id"]
        item = locations + "/" + location
        self.assertEqual(player.get(item).json()["name"], "Porto")
        other = root + "/" + master.post(root).json()["campaign_id"]
        move = {"location_id": location}
        self.assertEqual(master.post(other+"/party/move", json=move).status_code, 404)
        self.assertEqual(player.post(party+"/move", json=move).status_code, 403)
        self.assertEqual(master.post(party+"/move", json=move).status_code, 200)
        self.assertEqual(master.delete(item+"?version=1").status_code, 409)
        body["point"]["x"] = .9
        self.assertEqual(master.put(item+"?version=1", json=body).status_code, 200)
        self.assertEqual(master.put(item+"?version=1", json=body).status_code, 409)
        self.assertEqual(master.post(party+"/move", json={"location_id":"sharia"}).status_code, 200)
        self.assertEqual(master.delete(item+"?version=2").status_code, 204)
        self.assertEqual(player.get(item).status_code, 404)
        self.assertEqual(player.get(party).json()["location_id"], "sharia")
        history = master.get(party+"/history").json()
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["point"]["x"], .1)
        self.assertTrue(history[1]["timestamp"])
        self.assertTrue(history[1]["mover_id"])
        self.assertNotIn("mover_id", player.get(party+"/history").text)
        self.assertEqual(master.get(other+"/party/history").json(), [])
        snapshot = player.get(url).json()
        self.assertEqual(len(snapshot["history"]), 1)
        self.assertNotIn("mover_id", snapshot["party"])
        self.assertNotIn("mover_id", snapshot["history"][0])
        self.assertEqual(master.post(party+"/move", json={}).status_code, 422)
        self.assertEqual(master.post(party+"/move", json={"point":{"x":0,"y":1}}).status_code, 200)
        pins = "/app/atlas/pins"
        params = {"campaign_id": key}
        body = dict(title="Oculto", category="evento", continent_id="central",
                    point={"x": .5, "y": .3}, visibility="mestre")
        self.assertEqual(player.post(pins, params=params, json=body).status_code, 403)
        invalid = dict(body, continent_id="invalid")
        self.assertEqual(master.post(pins, params=params, json=invalid).status_code, 422)
        created = master.post(pins, params=params, json=body)
        self.assertEqual(created.status_code, 201)
        item = pins + "/" + created.json()["id"]
        self.assertEqual(player.get(item, params=params).status_code, 404)
        self.assertNotIn("Oculto", player.get(url).text)
        self.assertNotIn("Oculto", player.get(pins, params=params).text)
        body["visibility"] = "publico"
        self.assertEqual(master.put(item, params=params, json=body).status_code, 200)
        self.assertEqual(player.get(item, params=params).json()["title"], "Oculto")
        self.assertIn("Oculto", player.get(url).text)
        self.assertNotIn("Oculto", master.get(other).text)
        self.assertEqual(player.delete(item, params=params).status_code, 403)
        backup = "/app/atlas/backup"
        restore = "/app/atlas/restore"
        saved = master.post(backup, params=params).json()
        download = backup + "/" + saved["id"] + "/download"
        self.assertEqual(player.get(download).status_code, 403)
        archive = master.get(download).json()
        self.assertEqual(master.delete(item, params=params).status_code, 204)
        self.assertEqual(player.post(restore, params=params, json=archive).status_code, 403)
        tampered = dict(archive, sha256="0"*64)
        self.assertEqual(master.post(restore, params=params, json=tampered).status_code, 422)
        self.assertNotIn("Oculto", master.get(url).text)
        self.assertEqual(master.post(restore, params=params, json=archive).status_code, 200)
        self.assertIn("Oculto", player.get(url).text)
        private = dict(body, visibility="jogador", title="Individual")
        self.assertEqual(master.post(pins, params=params, json=private).status_code, 201)
        filters = dict(params, categoria="evento", continente="central", visibilidade="jogador", limit=1)
        page = player.get(pins, params=filters).json()
        self.assertEqual(page["total"], 1)
        self.assertEqual(page["items"][0]["title"], "Individual")
        self.assertEqual(player.get(pins, params=dict(filters, offset=1)).json()["items"], [])
        self.assertEqual(master.post(restore, params={"campaign_id":other.split("/")[-1]},
                                     json=archive).status_code, 422)
        outsider = TestClient(app, base_url="https://testserver")
        account = dict(email=f"{uuid4()}@example.test", password=uuid4().hex)
        self.assertEqual(outsider.post("/app/register", json=account).status_code, 201)
        self.assertEqual(outsider.post("/app/login", json=account).status_code, 200)
        self.assertEqual(master.post(url+"/players", json={"email":account["email"]}).status_code, 200)
        self.assertNotIn("Individual", outsider.get(url).text)
        self.assertEqual(outsider.get(pins, params=filters).json()["total"], 0)
        self.assertEqual(master.post(pins, params=params, json=private).status_code, 422)
