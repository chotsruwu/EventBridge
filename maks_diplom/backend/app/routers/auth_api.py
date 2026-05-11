from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth_utils import hash_password, verify_password
from app.database import get_db
from app.deps import get_optional_user
from app.jwt_auth import attach_auth_cookie, clear_auth_cookie, create_access_token
from app.models import User, UserRole
from app.schemas import LoginBody, RegisterAttendee, RegisterOrganizer, UserMe, UserPublic

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _token_response(user: User, *, status_code: int = 200) -> JSONResponse:
    token = create_access_token(user_id=user.id, role=user.role.value)
    body = UserPublic.model_validate(user).model_dump(mode="json")
    body["access_token"] = token
    body["token_type"] = "bearer"
    resp = JSONResponse(content=body, status_code=status_code)
    attach_auth_cookie(resp, token)
    return resp


@router.post("/register/attendee", status_code=201)
def register_attendee(payload: RegisterAttendee, db: Session = Depends(get_db)):
    if db.scalars(select(User).where(User.email == str(payload.email))).first():
        raise HTTPException(status_code=409, detail="Почта уже занята")
    if db.scalars(select(User).where(User.username == payload.username)).first():
        raise HTTPException(status_code=409, detail="Имя пользователя занято")
    u = User(
        email=str(payload.email).lower(),
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=UserRole.attendee,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return _token_response(u, status_code=201)


@router.post("/register/organizer", status_code=201)
def register_organizer(payload: RegisterOrganizer, db: Session = Depends(get_db)):
    if db.scalars(select(User).where(User.email == str(payload.email))).first():
        raise HTTPException(status_code=409, detail="Почта уже занята")
    if db.scalars(select(User).where(User.username == payload.username)).first():
        raise HTTPException(status_code=409, detail="Имя пользователя занято")
    u = User(
        email=str(payload.email).lower(),
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=UserRole.organizer,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return _token_response(u, status_code=201)


@router.post("/login")
def login(payload: LoginBody, db: Session = Depends(get_db)):
    u = db.scalars(select(User).where(User.email == str(payload.email).lower())).first()
    if not u or not verify_password(payload.password, u.password_hash):
        raise HTTPException(status_code=401, detail="Неверная почта или пароль")
    return _token_response(u, status_code=200)


@router.post("/logout")
def logout():
    resp = JSONResponse({"ok": True})
    clear_auth_cookie(resp)
    return resp


@router.get("/me", response_model=UserMe | None)
def me(user: Optional[User] = Depends(get_optional_user)):
    if not user:
        return None
    return UserMe(
        id=user.id,
        username=user.username,
        role=user.role,
        email=user.email,
    )
