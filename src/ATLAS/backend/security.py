from collections import OrderedDict, deque
from time import monotonic
from threading import Lock

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse

from sessao import chave_sessao, usuario_autenticado
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
STATIC = {"/app/atlas/" + p.name for p in WEB.glob("*") if p.is_file()}


class AtlasSecurity:
    """Janela móvel local para o processo único do Compose."""

    def __init__(self, app):
        self.app = app
        self.windows = OrderedDict()
        self.lock = Lock()

    def allowed(self, key):
        with self.lock:
            now = monotonic()
            while self.windows and next(iter(self.windows.values()))[-1] <= now - 60:
                self.windows.popitem(last=False)
            hits = self.windows.setdefault(key, deque())
            while hits and hits[0] <= now - 60:
                hits.popleft()
            if len(hits) >= 100:
                return False
            hits.append(now)
            self.windows.move_to_end(key)
            return True

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/app/atlas"):
            return await self.app(scope, receive, send)
        request = Request(scope)

        async def secure(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Frame-Options"] = "DENY"
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Cache-Control"] = "private, no-store"
                headers["Content-Security-Policy"] = (
                    "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                    "frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")
                if scope["scheme"] == "https":
                    headers["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        origin = request.headers.get("origin")
        if origin and origin != f"{request.url.scheme}://{request.url.netloc}":
            return await JSONResponse({"detail":"Origem inválida"}, 403)(scope, receive, secure)
        if request.url.path not in STATIC:
            key = request.client.host if request.client else "anonymous"
            if chave_sessao(request):
                try:
                    key = await run_in_threadpool(usuario_autenticado, request)
                    request.state.atlas_user = key
                except HTTPException as exc:
                    if exc.status_code != 401:
                        raise
            if not self.allowed(key):
                return await JSONResponse({"detail":"Limite por minuto"}, 429,
                                          headers={"Retry-After":"60"})(scope, receive, secure)
        await self.app(scope, receive, secure)
