"""Local demo accounts. These sessions do not grant document access."""

import hashlib
import hmac
import secrets
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from eke_ops.core.config import settings
from eke_ops.infrastructure.db.session import engine

router = APIRouter(prefix="/auth", tags=["Demo authentication"])
bearer = HTTPBearer(auto_error=False)
ITERATIONS = 600_000


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    display_name: str = Field(min_length=1, max_length=60)


def password_hash(password: str, salt: str) -> str:
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return f"{salt}${digest.hex()}"


def normalize_email(email: str) -> str:
    value = email.strip().lower()
    if value.count("@") != 1 or any(not part for part in value.split("@")) or any(c.isspace() for c in value):
        raise HTTPException(status_code=422, detail="invalid email")
    return value


def demo_enabled() -> None:
    if not settings.enable_demo_auth:
        raise HTTPException(status_code=503, detail="demo authentication is disabled")


@router.post("/register", status_code=201, dependencies=[Depends(demo_enabled)])
def register(body: Registration) -> dict:
    name = body.display_name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="display name required")
    account = {"id": str(uuid4()), "email": normalize_email(body.email), "display_name": name,
               "password_hash": password_hash(body.password, secrets.token_hex(16))}
    try:
        with engine.begin() as connection:
            connection.execute(text("""INSERT INTO eke_demo.demo_accounts
                (id, email, display_name, password_hash)
                VALUES (:id, :email, :display_name, :password_hash)"""), account)
    except IntegrityError as exc:
        raise HTTPException(status_code=409, detail="email already registered") from exc
    return {key: account[key] for key in ("id", "email", "display_name")}


@router.post("/login", dependencies=[Depends(demo_enabled)])
def login(body: Credentials) -> dict:
    email = normalize_email(body.email)
    with engine.begin() as connection:
        account = connection.execute(text("SELECT * FROM eke_demo.demo_accounts WHERE email = :email"),
                                     {"email": email}).mappings().first()
        stored = account["password_hash"] if account else password_hash("invalid-password", "00" * 16)
        salt = stored.split("$", 1)[0]
        if not hmac.compare_digest(password_hash(body.password, salt), stored) or account is None:
            raise HTTPException(status_code=401, detail="invalid email or password")
        token = secrets.token_urlsafe(32)
        connection.execute(text("""INSERT INTO eke_demo.demo_sessions (token_hash, account_id, expires_at)
            VALUES (:token_hash, :account_id, now() + interval '8 hours')"""),
            {"token_hash": hashlib.sha256(token.encode()).hexdigest(), "account_id": account["id"]})
    return {"access_token": token, "token_type": "bearer", "expires_in": 28800,
            "user": {key: account[key] for key in ("id", "email", "display_name")}}


def session(credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)]) -> tuple[dict, str]:
    if credentials is None:
        raise HTTPException(status_code=401, detail="bearer token required")
    token_hash = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    with engine.connect() as connection:
        account = connection.execute(text("""SELECT a.id, a.email, a.display_name
            FROM eke_demo.demo_sessions s JOIN eke_demo.demo_accounts a ON a.id = s.account_id
            WHERE s.token_hash = :token_hash AND s.expires_at > now()"""),
            {"token_hash": token_hash}).mappings().first()
    if not account:
        raise HTTPException(status_code=401, detail="invalid or expired token")
    return dict(account), token_hash


@router.get("/me", dependencies=[Depends(demo_enabled)])
def me(current: Annotated[tuple[dict, str], Depends(session)]) -> dict:
    return current[0]


@router.post("/logout", status_code=204, dependencies=[Depends(demo_enabled)])
def logout(current: Annotated[tuple[dict, str], Depends(session)]) -> None:
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM eke_demo.demo_sessions WHERE token_hash = :token_hash"),
                           {"token_hash": current[1]})
