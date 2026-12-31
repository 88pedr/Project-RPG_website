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
