"""FastAPI application with authentication (registration & login)."""

import logging
import re
import sys
from mysql.connector import Error as MySQLError

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response, status
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel, Field

from catalogo import inicializar, router as router_catalogo
from ficha import migrar_fichas, router as router_ficha
from foto import migrar_fotos, router as router_foto
from sessao import iniciar_sessao, migrar_sessoes, router as router_sessao
from db import get_db_connection, init_db, register_user, verify_user
from recuperacao import iniciar, confirmar_codigo, trocar_senha, migrar_contas

sys.path.append(str(Path(__file__).resolve().parents[2]))
import grimorio
from ATLAS.backend.api import router as router_atlas
from ATLAS.backend.security import AtlasSecurity

API_PREFIX = "/app"


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    nome_personagem: str | None = Field(default=None, max_length=80)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class RecoveryRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    nome_personagem: str = Field(default="", max_length=80)


class CodeRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    codigo: str = Field(pattern=r"^[A-Za-z0-9_-]{24}$")


class ResetRequest(BaseModel):
    reset_token: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")
    nova_senha: str = Field(min_length=8, max_length=128)


@asynccontextmanager
async def lifespan(app: FastAPI):
    with get_db_connection() as connection:
        init_db(connection)
        migrar_contas(connection)
        migrar_sessoes(connection)
        migrar_fichas(connection)
        migrar_fotos(connection)
        grimorio.migrate(connection)
    app.state.catalogo = inicializar()
    try:
        yield
    finally:
        if app.state.catalogo is not None:
            app.state.catalogo.fechar()


app = FastAPI(
    title="MUSHOKO API",
    version="0.1.0",
    description="API for MUSHOKO site with authentication",
    lifespan=lifespan,
)


app.include_router(router_catalogo)
app.include_router(router_sessao)
app.include_router(router_ficha)
app.include_router(router_foto)
app.include_router(grimorio.router)
app.include_router(router_atlas)
app.add_middleware(AtlasSecurity)


@app.middleware("http")
async def proteger_respostas(request: Request, call_next):
    resposta = await call_next(request)
    if request.url.path.startswith("/app/"):
        resposta.headers["Cache-Control"] = "private, no-store"
    elif request.url.path.startswith("/src/APP/") and (
        request.url.path.endswith(("/", ".html", ".js", ".css"))
    ):
        resposta.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resposta


@app.exception_handler(MySQLError)
async def falha_mysql(request, exc):
    logging.getLogger(__name__).error("Falha de persistência (MySQL %s)", exc.errno)
    return JSONResponse(status_code=503, content={"detail": "Serviço temporariamente indisponível."})


@app.exception_handler(RequestValidationError)
async def dados_invalidos(request, exc):
    return JSONResponse(status_code=422, content={"detail": "Confira os dados informados."})


@app.get(f"{API_PREFIX}/", include_in_schema=False)
async def root():
    """Root health check endpoint."""
    return {"message": "API is running", "status": "ok"}


@app.post(f"{API_PREFIX}/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    """Register a new user with email and password.

    - E-mail must be unique (duplicate returns 400)
    - Password is hashed with Argon2id (unique salt per account)
    """
    email = payload.email.strip()
    nome = payload.nome_personagem.strip() if payload.nome_personagem is not None else None
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=422, detail="E-mail inválido.")
    if nome is not None and (not nome or '@' in nome or not nome.isprintable()):
        raise HTTPException(status_code=422, detail="Nome de personagem inválido.")
    with get_db_connection() as connection:
        result = register_user(connection, email, payload.password, nome)

    if result["status"] == "error":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"],
        )

    return {"status": "created"}


@app.post(f"{API_PREFIX}/login")
def login(payload: LoginRequest, request: Request, response: Response):
    """Login with email and password.

    - Starts a session if credentials are valid
    - Returns 401 if email not found or password incorrect
    """
    with get_db_connection() as connection:
        user = verify_user(connection, payload.email.strip(), payload.password)
        if user is not None:
            iniciar_sessao(connection, request, response, user["id"])

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid e-mail or password.",
        )

    return {
        "status": "success",
        "nome_personagem": user["nome_personagem"],
    }

@app.post(f"{API_PREFIX}/password-reset/request", status_code=202)
def solicitar_recuperacao(payload: RecoveryRequest, background: BackgroundTasks):
    background.add_task(iniciar, payload.email.strip(), payload.nome_personagem.strip())
    return {"status": "accepted"}


@app.post(f"{API_PREFIX}/password-reset/verify")
def verificar_recuperacao(payload: CodeRequest):
    reset_token = confirmar_codigo(payload.email.strip(), payload.codigo)
    if reset_token is None:
        raise HTTPException(status_code=400, detail="Código inválido ou expirado.")
    return {"reset_token": reset_token}


@app.post(f"{API_PREFIX}/password-reset/confirm", status_code=204)
def concluir_recuperacao(payload: ResetRequest):
    if not trocar_senha(payload.reset_token, payload.nova_senha):
        raise HTTPException(status_code=400, detail="Autorização inválida ou expirada.")


SITE_DIR = Path(__file__).resolve().parents[3]


@app.get("/", include_in_schema=False)
def index():
    return RedirectResponse("/src/APP/")


app.mount("/src/APP", StaticFiles(directory=SITE_DIR / "src" / "APP", html=True, check_dir=False))
atlas_dir = SITE_DIR / "src" / "ATLAS"
app.mount("/src/ATLAS/contracts", StaticFiles(directory=atlas_dir / "contracts"))
if (atlas_dir / "web").is_dir():
    app.mount("/app/atlas", StaticFiles(directory=atlas_dir / "web", html=True))
app.mount("/images", StaticFiles(directory=SITE_DIR / "images", check_dir=False))
