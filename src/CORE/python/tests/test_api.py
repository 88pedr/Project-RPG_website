import os
import unittest
from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from PIL import Image

import db
from main import app
from sessao import COOKIE


class TestAPI(unittest.TestCase):
    def test_anonimo(self):
        cliente = TestClient(app)
        for rota in ("/app/ficha", "/app/foto"):
            self.assertEqual(cliente.get(rota).status_code, 401)

    def test_erro_conector_sem_detalhes(self):
        erro = db.mysql.connector.Error("dado-privado", errno=1045)
        with patch.dict(os.environ, DB_PORT="3306", **dict.fromkeys(
            ["DB_HOST", "DB_NAME", "DB_PASSWORD", "DB_USER"], "teste"
        )), patch.object(db.mysql.connector, "connect", side_effect=erro):
            with self.assertLogs("db", "ERROR") as logs:
                with self.assertRaises(db.mysql.connector.Error) as falha:
                    db.get_db_connection()
            self.assertNotIn("dado-privado", str(falha.exception))
            self.assertNotIn("dado-privado", str(logs.output))
            self.assertIn("1045", str(logs.output))

    @unittest.skipUnless(os.getenv("MUSHOKO_TEST_MYSQL") == "1" and
                         os.getenv("DB_NAME") == "mushoko_test" and
                         os.getenv("DB_HOST") == "127.0.0.1", "Requer MySQL descartável")
    def test_isolamento_e_revogacao(self):
        def cadastrar(cliente, nome):
            dados = {"email": uuid4().hex + "@example.test", "password": uuid4().hex}
            cadastro = dict(dados, nome_personagem=nome)
            self.assertEqual(cliente.post("/app/register", json=cadastro).status_code, 201)
            with self.assertLogs("db", "WARNING") as logs:
                self.assertEqual(cliente.post("/app/register", json=cadastro).status_code, 400)
                invalido = dict(dados, password="senha-errada")
                self.assertEqual(cliente.post("/app/login", json=invalido).status_code, 401)
            self.assertNotIn(dados["email"], str(logs.output))
            self.assertEqual(cliente.post("/app/login", json=dados).status_code, 200)

        with TestClient(app, base_url="https://testserver") as a:
            b = TestClient(app, base_url="https://testserver")
            cadastrar(a, "Lua")
            cadastrar(b, "Sol")
            ficha = {"nome_personagem": "Luar", "campos": {}}
            self.assertEqual(a.put("/app/ficha", json=ficha).status_code, 200)
            foto = BytesIO()
            Image.new("RGB", (64, 64)).save(foto, "PNG")
            envio = a.put("/app/foto", content=foto.getvalue(), headers={"Content-Type": "image/png"})
            self.assertEqual(envio.status_code, 204)
            self.assertEqual(a.get("/app/foto").status_code, 200)
            self.assertEqual(b.get("/app/foto").status_code, 404)
            self.assertEqual(b.get("/app/ficha").json()["nome_personagem"], "Sol")
            self.assertEqual(a.get("/app/ficha").json()["nome_personagem"], "Luar")
            anterior = a.cookies[COOKIE]
            self.assertEqual(a.post("/app/logout").status_code, 204)
            a.cookies.set(COOKIE, anterior)
            self.assertEqual(a.get("/app/ficha").status_code, 401)
            self.assertEqual(a.get("/app/foto").status_code, 401)
            self.assertEqual(b.get("/app/ficha").status_code, 200)
