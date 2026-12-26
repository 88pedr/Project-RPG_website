"""FastAPI application with authentication (registration & login)."""

from fastapi import FastAPI, HTTPException, status
from contextlib import asynccontextmanager
from pydantic import BaseModel

from db import get_db_connection, init_db, register_user, verify_user

API_PREFIX = "/app"


class RegisterRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


app = FastAPI(
    title="MUSHOKO API",
    version="0.1.0",
    description="API for MUSHOKO site with authentication",
)

#estudar o qual ação esta sendo afetada pelo @
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    connection = get_db_connection()
    init_db(connection)
    yield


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
    connection = get_db_connection()
    result = register_user(connection, payload.email, payload.password)
    connection.close()

    if result["status"] == "error":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"],
        )

    return {
        "status": "created",
        "user_id": result["user_id"],
        "email": result["email"],
        "note": "Password hashed with Argon2id - same password yields different hashes",
    }


@app.post(f"{API_PREFIX}/login")
def login(payload: LoginRequest):
    """Login with email and password.

    - Returns user ID if credentials are valid
    - Returns 401 if email not found or password incorrect
    """
    connection = get_db_connection()
    user = verify_user(connection, payload.email, payload.password)
    connection.close()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid e-mail or password.",
        )

    return {
        "status": "success",
        "user_id": user["id"],
        "email": user["email"],
    }