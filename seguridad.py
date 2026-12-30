"""Deja usar el agente solo desde su propia página en esta PC.

Pipecat ya escucha solo en localhost, pero acepta pedidos de cualquier web que tengas abierta.
"""

from urllib.parse import urlsplit

from starlette.responses import PlainTextResponse
from starlette.websockets import WebSocketClose

HOSTS_LOCALES = ("localhost", "127.0.0.1")


def permitido(host, origen):
    """El Host debe ser local (evita trucos de DNS) y el Origin, si viene, ser esta misma página."""
    if host.rsplit(":", 1)[0].lower() not in HOSTS_LOCALES:
        return False
    return not origen or urlsplit(origen).netloc.lower() == host.lower()


class SoloLocal:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            cabeceras = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
            if not permitido(cabeceras.get("host", ""), cabeceras.get("origin", "")):
                if scope["type"] == "websocket":
                    return await WebSocketClose(code=1008)(scope, receive, send)
                return await PlainTextResponse("No permitido", status_code=403)(scope, receive, send)
        await self.app(scope, receive, send)
