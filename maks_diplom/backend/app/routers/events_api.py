import csv
import logging
from datetime import datetime
from io import StringIO
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user, require_attendee, require_organizer
from app.ical import build_event_ics
from app.mail import send_event_registration_email, send_organizer_guest_list_email
from app.models import Category, Event, EventRegistration, Organization, User
from app.schemas import EventCreate, EventGuestRow, EventRead, EventUpdate, RegistrationResult

router = APIRouter(prefix="/api/events", tags=["events"])
log = logging.getLogger(__name__)


def _format_start(dt: datetime) -> str:
    return dt.strftime("%d.%m.%Y %H:%M")


def _event_registration_rows(db: Session, event_id: int) -> list[tuple[EventRegistration, User]]:
    stmt = (
        select(EventRegistration, User)
        .join(User, User.id == EventRegistration.user_id)
        .where(EventRegistration.event_id == event_id)
        .order_by(EventRegistration.created_at.asc())
    )
    return list(db.execute(stmt).all())


def _event_read_options():
    return (
        joinedload(Event.category),
        joinedload(Event.organization),
    )


def registration_counts_for_events(db: Session, event_ids: list[int]) -> dict[int, int]:
    if not event_ids:
        return {}
    stmt = (
        select(EventRegistration.event_id, func.count())
        .where(EventRegistration.event_id.in_(event_ids))
        .group_by(EventRegistration.event_id)
    )
    return {int(r[0]): int(r[1]) for r in db.execute(stmt).all()}


def event_to_read(db: Session, ev: Event) -> EventRead:
    counts = registration_counts_for_events(db, [ev.id])
    return EventRead.model_validate(ev).model_copy(
        update={"registration_count": counts.get(ev.id, 0)}
    )


def events_to_read_list(db: Session, events: list[Event]) -> list[EventRead]:
    ids = [e.id for e in events]
    counts = registration_counts_for_events(db, ids)
    return [
        EventRead.model_validate(ev).model_copy(update={"registration_count": counts.get(ev.id, 0)})
        for ev in events
    ]


@router.get("", response_model=list[EventRead])
def list_events(
    db: Session = Depends(get_db),
    q: str | None = Query(None, description="Поиск по названию и описанию"),
    category_slug: str | None = None,
    from_date: datetime | None = None,
    organization_id: int | None = Query(None, description="Фильтр по организации"),
    limit: int = Query(50, ge=1, le=200),
):
    stmt = select(Event).options(*_event_read_options()).order_by(Event.start_at.asc())
    if organization_id is not None:
        stmt = stmt.where(Event.organization_id == organization_id)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Event.title.ilike(like), Event.description.ilike(like)))
    if category_slug:
        stmt = stmt.join(Category).where(Category.slug == category_slug)
    if from_date:
        stmt = stmt.where(Event.start_at >= from_date)
    stmt = stmt.limit(limit)
    events = list(db.scalars(stmt).unique().all())
    return events_to_read_list(db, events)


@router.get("/ical/{slug}")
def download_event_ical(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    ev = db.scalars(select(Event).where(Event.slug == slug)).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    base = str(request.base_url).rstrip("/")
    event_url = f"{base}/events/{slug}"
    body = build_event_ics(ev, event_url=event_url)
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in slug)[:80]
    return Response(
        content=body,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe}.ics"'},
    )


@router.get("/by-id/{event_id}/registrations")
def list_event_guests(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_organizer),
    format: Literal["json", "csv"] = Query("json", description="json или csv"),
):
    ev = db.get(Event, event_id)
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    org = db.scalars(
        select(Organization).where(
            Organization.id == ev.organization_id,
            Organization.owner_id == user.id,
        )
    ).first()
    if not org:
        raise HTTPException(status_code=403, detail="Нет доступа к этому мероприятию")

    rows = _event_registration_rows(db, event_id)

    if format == "csv":
        buf = StringIO()
        w = csv.writer(buf)
        w.writerow(["username", "email", "registered_at"])
        for reg, u in rows:
            w.writerow([u.username, u.email, reg.created_at.isoformat()])
        payload = "\ufeff" + buf.getvalue()

        owner = db.get(User, org.owner_id)
        if owner and owner.email:
            guest_tuples = [(u.username, u.email, reg.created_at.isoformat()) for reg, u in rows]
            try:
                send_organizer_guest_list_email(
                    to_addr=owner.email,
                    organizer_display=owner.username,
                    event_title=ev.title,
                    event_id=event_id,
                    guests=guest_tuples,
                )
            except Exception as exc:
                log.warning("Не удалось отправить список гостей на почту организатору: %s", exc)

        return Response(
            content=payload,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="guests-{event_id}.csv"',
            },
        )

    return [
        EventGuestRow(username=u.username, email=u.email, registered_at=reg.created_at)
        for reg, u in rows
    ]


@router.get("/{slug}", response_model=EventRead)
def get_event(slug: str, db: Session = Depends(get_db)):
    ev = db.scalars(
        select(Event).options(*_event_read_options()).where(Event.slug == slug)
    ).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    return event_to_read(db, ev)


@router.post("/{slug}/register", response_model=RegistrationResult)
def register_for_event(
    slug: str,
    user: User = Depends(require_attendee),
    db: Session = Depends(get_db),
):
    ev = db.scalars(
        select(Event)
        .options(
            joinedload(Event.organization).joinedload(Organization.owner),
        )
        .where(Event.slug == slug)
    ).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")

    exists = db.scalars(
        select(EventRegistration).where(
            EventRegistration.event_id == ev.id,
            EventRegistration.user_id == user.id,
        )
    ).first()
    if exists:
        return RegistrationResult(ok=True, message="Вы уже записаны на это мероприятие.")

    db.add(EventRegistration(event_id=ev.id, user_id=user.id))
    db.commit()

    org_name = ev.organization.name if ev.organization else "Организатор"
    extra_parts: list[str] = []
    if ev.details:
        extra_parts.append(ev.details if len(ev.details) <= 800 else ev.details[:800] + "…")
    if ev.venue_info:
        extra_parts.append(ev.venue_info)
    if ev.program:
        extra_parts.append("Программа:\n" + ev.program)
    extra = "\n\n".join(extra_parts)

    try:
        send_event_registration_email(
            to_addr=user.email,
            user_display=user.username,
            event_title=ev.title,
            event_location=ev.location,
            start_human=_format_start(ev.start_at),
            organizer_name=org_name,
            extra_notes=extra,
        )
    except Exception as exc:
        log.warning("Не удалось отправить письмо участнику после записи: %s", exc)

    owner = ev.organization.owner if ev.organization else None
    if owner and owner.email:
        reg_rows = _event_registration_rows(db, ev.id)
        guest_tuples = [(u.username, u.email, reg.created_at.isoformat()) for reg, u in reg_rows]
        try:
            send_organizer_guest_list_email(
                to_addr=owner.email,
                organizer_display=owner.username,
                event_title=ev.title,
                event_id=ev.id,
                guests=guest_tuples,
            )
        except Exception as exc:
            log.warning("Не удалось отправить письмо организатору после новой записи: %s", exc)

    return RegistrationResult(
        ok=True,
        message="Вы в списке гостей. Детали и напоминание улетят на почту — загляните во «Мои записи», чтобы не потерять ссылку.",
    )


def _ensure_org_owned(db: Session, user: User, organization_id: int) -> Organization:
    org = db.scalars(
        select(Organization).where(
            Organization.id == organization_id,
            Organization.owner_id == user.id,
        )
    ).first()
    if not org:
        raise HTTPException(status_code=403, detail="Нет доступа к этой организации")
    return org


@router.post("", response_model=EventRead, status_code=201)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_organizer),
):
    _ensure_org_owned(db, user, payload.organization_id)
    cat = db.get(Category, payload.category_id)
    if not cat:
        raise HTTPException(status_code=400, detail="Категория не найдена")
    exists = db.scalars(select(Event).where(Event.slug == payload.slug)).first()
    if exists:
        raise HTTPException(status_code=409, detail="Такой slug уже занят")
    ev = Event(
        title=payload.title,
        slug=payload.slug,
        description=payload.description,
        details=payload.details,
        program=payload.program,
        venue_info=payload.venue_info,
        location=payload.location,
        start_at=payload.start_at,
        end_at=payload.end_at,
        category_id=payload.category_id,
        organization_id=payload.organization_id,
        contact_email=str(payload.contact_email) if payload.contact_email else None,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    ev = db.scalars(
        select(Event).options(*_event_read_options()).where(Event.id == ev.id)
    ).first()
    return event_to_read(db, ev)


@router.patch("/by-id/{event_id}", response_model=EventRead)
def update_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_organizer),
):
    ev = db.get(Event, event_id)
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    _ensure_org_owned(db, user, ev.organization_id)
    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data:
        cat = db.get(Category, data["category_id"])
        if not cat:
            raise HTTPException(status_code=400, detail="Категория не найдена")
    if "contact_email" in data and data["contact_email"] is not None:
        data["contact_email"] = str(data["contact_email"])
    for k, v in data.items():
        setattr(ev, k, v)
    db.commit()
    db.refresh(ev)
    ev = db.scalars(
        select(Event).options(*_event_read_options()).where(Event.id == ev.id)
    ).first()
    return event_to_read(db, ev)


@router.delete("/by-id/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_organizer),
):
    ev = db.get(Event, event_id)
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    _ensure_org_owned(db, user, ev.organization_id)
    db.delete(ev)
    db.commit()
    return None
