from typing import Annotated, Optional

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.jwt_auth import get_user_from_request
from app.models import User, UserRole


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
) -> Optional[User]:
    return get_user_from_request(request, db)


def get_current_user(
    user: Annotated[Optional[User], Depends(get_optional_user)],
) -> User:
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Требуется вход")
    return user


def require_attendee(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    if user.role != UserRole.attendee:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Нужна роль участника")
    return user


def require_organizer(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    if user.role != UserRole.organizer:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Нужна роль организатора")
    return user
