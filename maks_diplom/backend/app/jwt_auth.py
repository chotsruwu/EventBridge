"""JWT: выдача при входе/регистрации, чтение из Cookie или Authorization."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Request
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User

ALGORITHM = "HS256"
COOKIE_NAME = "access_token"


def _signing_key() -> str:
    return settings.jwt_secret_key or settings.secret_key


def create_access_token(*, user_id: int, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, _signing_key(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, _signing_key(), algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None


def token_from_request(request: Request) -> str | None:
    auth = request.headers.get("authorization") or request.headers.get("Authorization")
    if auth and auth.lower().startswith("bearer "):
        return auth[7:].strip() or None
    return request.cookies.get(COOKIE_NAME)


def jwt_cookie_params() -> dict[str, Any]:
    max_age = int(settings.jwt_expire_minutes * 60)
    return {
        "key": COOKIE_NAME,
        "httponly": True,
        "max_age": max_age,
        "samesite": "lax",
        "path": "/",
        "secure": settings.cookie_secure,
    }


def attach_auth_cookie(response, token: str):
    response.set_cookie(value=token, **jwt_cookie_params())


def clear_auth_cookie(response):
    response.delete_cookie(COOKIE_NAME, path="/")


def get_user_from_request(request: Request, db: Session) -> User | None:
    raw = token_from_request(request)
    if not raw:
        return None
    payload = decode_access_token(raw)
    if not payload:
        return None
    return user_from_token_payload(db, payload)


def user_from_token_payload(db: Session, payload: dict[str, Any]) -> User | None:
    try:
        uid = int(payload.get("sub", ""))
    except (TypeError, ValueError):
        return None
    return db.get(User, uid)


def is_valid_token_string(token: str | None) -> bool:
    if not token:
        return False
    return decode_access_token(token) is not None
