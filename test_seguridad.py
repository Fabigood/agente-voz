"""Prueba el filtro con el servidor real de Pipecat, sin cargar modelos.

  python -m unittest
"""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pipecat.runner import run
from starlette.websockets import WebSocketDisconnect

from seguridad import SoloLocal, permitido

PROPIO = "http://localhost:7860"


class PruebaSeguridad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run.app.add_middleware(SoloLocal)
        with patch("sys.argv", ["bot.py", "-t", "webrtc"]), patch.object(run.uvicorn, "run") as servidor:
            run.main()
        cls.escucha = servidor.call_args.kwargs["host"]
        cls.web = TestClient(run.app, base_url=PROPIO)

    def test_solo_escucha_en_esta_pc(self):
        self.assertEqual(self.escucha, "localhost")

    def test_la_pagina_propia_funciona(self):
        self.assertEqual(self.web.get("/status").status_code, 200)
        self.assertEqual(self.web.post("/start", json={}, headers={"Origin": PROPIO}).status_code, 200)

    def test_otra_web_no_entra(self):
        for origen in ("https://malo.example", "http://localhost:3000", "null"):
            r = self.web.post("/start", content="{}", headers={"Origin": origen, "Content-Type": "text/plain"})
            self.assertEqual(r.status_code, 403, origen)
        self.assertEqual(self.web.get("/status", headers={"Host": "malo.example:7860"}).status_code, 403)

    def test_websocket_de_otra_web(self):
        with self.assertRaises(WebSocketDisconnect):
            with self.web.websocket_connect("/ws-client", headers={"Origin": "https://malo.example"}):
                pass

    def test_otro_puerto(self):
        self.assertTrue(permitido("127.0.0.1:9000", "http://127.0.0.1:9000"))
        self.assertFalse(permitido("", ""))


if __name__ == "__main__":
    unittest.main()
