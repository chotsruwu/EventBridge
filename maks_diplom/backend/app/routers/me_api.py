from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user
from app.models import Event, EventRegistration, User, UserRole
from app.routers.events_api import registration_counts_for_events
from app.schemas import EventRead, MyRegistrationItem

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("/registrations", response_model=list[MyRegistrationItem])
def my_registrations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != UserRole.attendee:
        return []

    regs = list(
        db.scalars(
            select(EventRegistration)
            .options(
                joinedload(EventRegistration.event).options(
                    joinedload(Event.category),
                    joinedload(Event.organization),
                )
            )
            .where(EventRegistration.user_id == user.id)
            .order_by(EventRegistration.created_at.desc())
        )
        .unique()
        .all()
    )
    if not regs:
        return []

    events = [r.event for r in regs]
    counts = registration_counts_for_events(db, [e.id for e in events])
    items: list[MyRegistrationItem] = []
    for r in regs:
        ev = r.event
        er = EventRead.model_validate(ev).model_copy(
            update={"registration_count": counts.get(ev.id, 0)}
        )
        items.append(MyRegistrationItem(registered_at=r.created_at, event=er))
    return items
