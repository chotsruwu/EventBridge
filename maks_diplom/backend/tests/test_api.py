import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth_utils import hash_password
from app.database import SessionLocal
from app.main import app
from app.models import Category, Event, Organization, User, UserRole


def _register_organizer_create_org_and_event(client, suffix: str) -> str:
    """Регистрация организатора, организация и одно мероприятие. Возвращает slug события."""
    email = f"org_{suffix}@example.com"
    username = f"u_{suffix}"[:20]
    assert (
        client.post(
            "/api/auth/register/organizer",
            json={
                "email": email,
                "username": username,
                "password": "testpass12345",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"email": email, "password": "testpass12345"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/organizations",
            json={"name": f"Организация {suffix}"},
        ).status_code
        == 201
    )
    org_id = client.get("/api/organizations/mine").json()[0]["id"]
    cat_id = client.get("/api/categories").json()[0]["id"]
    slug_ev = f"evt-{suffix}"
    start = datetime.now(timezone.utc) + timedelta(days=10)
    assert (
        client.post(
            "/api/events",
            json={
                "title": f"Событие {suffix}",
                "slug": slug_ev,
                "description": "Описание не короче десяти символов здесь.",
                "location": "Ростов-на-Дону",
                "start_at": start.isoformat(),
                "category_id": cat_id,
                "organization_id": org_id,
            },
        ).status_code
        == 201
    )
    return slug_ev


def test_categories_list(client):
    r = client.get("/api/categories")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "slug" in data[0]


def test_events_list_empty_or_shaped(client):
    r = client.get("/api/events")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    if len(data) >= 1:
        assert "slug" in data[0]
        assert "organization" in data[0]


def test_event_detail(client):
    suf = uuid.uuid4().hex[:10]
    slug = _register_organizer_create_org_and_event(client, suf)
    d = client.get(f"/api/events/{slug}")
    assert d.status_code == 200
    body = d.json()
    assert body["slug"] == slug
    assert body["title"]
    assert body["organization_id"] >= 1
    assert "registration_count" in body
    assert body["registration_count"] == 0


def test_create_and_search_event(client):
    suf = uuid.uuid4().hex[:10]
    slug = _register_organizer_create_org_and_event(client, suf)
    found = client.get("/api/events", params={"q": "Событие"})
    assert found.status_code == 200
    slugs = [e["slug"] for e in found.json()]
    assert slug in slugs


def test_my_registrations_and_ical(client):
    suf = uuid.uuid4().hex[:10]
    event_slug = _register_organizer_create_org_and_event(client, suf + "m")

    with TestClient(app) as guest:
        email = f"my_{suf}@example.com"
        username = f"my_{suf}"[:18]
        assert (
            guest.post(
                "/api/auth/register/attendee",
                json={
                    "email": email,
                    "username": username,
                    "password": "longpassword1",
                },
            ).status_code
            == 201
        )
        assert (
            guest.post(
                "/api/auth/login",
                json={"email": email, "password": "longpassword1"},
            ).status_code
            == 200
        )
        assert guest.post(f"/api/events/{event_slug}/register").status_code == 200
        mine = guest.get("/api/me/registrations")
        assert mine.status_code == 200
        rows = mine.json()
        assert len(rows) == 1
        assert rows[0]["event"]["slug"] == event_slug
        ical = guest.get(f"/api/events/ical/{event_slug}")
        assert ical.status_code == 200
        assert "BEGIN:VCALENDAR" in ical.text
        assert "SUMMARY:" in ical.text

    eid = client.get(f"/api/events/{event_slug}").json()["id"]
    r = client.get(f"/api/events/by-id/{eid}/registrations")
    assert r.status_code == 200
    guests = r.json()
    assert len(guests) == 1
    assert guests[0]["username"] == username
    csv = client.get(f"/api/events/by-id/{eid}/registrations?format=csv")
    assert csv.status_code == 200
    assert "username" in csv.text
    assert username in csv.text


def test_register_attendee_and_rsvp(client):
    suf = uuid.uuid4().hex[:10]
    event_slug = _register_organizer_create_org_and_event(client, suf + "o")

    email = f"guest_{suf}@example.com"
    username = f"guest_{suf}"
    assert (
        client.post(
            "/api/auth/register/attendee",
            json={
                "email": email,
                "username": username,
                "password": "longpassword1",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"email": email, "password": "longpassword1"},
        ).status_code
        == 200
    )
    r = client.post(f"/api/events/{event_slug}/register")
    assert r.status_code == 200
    body = r.json()
    assert body.get("ok") is True


def test_root_redirects_unauthenticated_to_register(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 302
    assert "/register" in (r.headers.get("location") or "")


def test_html_home_when_authenticated(client):
    suf = uuid.uuid4().hex[:8]
    _register_organizer_create_org_and_event(client, suf)
    r = client.get("/")
    assert r.status_code == 200
    assert "EventBridge" in r.text


def test_register_page_redirects(client):
    assert client.get("/register/attendee", follow_redirects=False).status_code == 302
    assert client.get("/register/organizer", follow_redirects=False).status_code == 302


def test_models_roundtrip():
    """Прямая проверка ORM на SQLite (без HTTP)."""
    suf = uuid.uuid4().hex[:8]
    db: Session = SessionLocal()
    try:
        u = User(
            email=f"orm_u_{suf}@example.com",
            username=f"orm_u_{suf}",
            password_hash=hash_password("pw"),
            role=UserRole.organizer,
        )
        db.add(u)
        db.commit()
        db.refresh(u)
        o = Organization(name="ORM Org", slug=f"orm-org-{suf}", owner_id=u.id)
        db.add(o)
        db.commit()
        db.refresh(o)
        c = Category(name=f"TempCat ORM {suf}", slug=f"temp-cat-orm-{suf}")
        db.add(c)
        db.commit()
        db.refresh(c)
        ev = Event(
            title="ORM тест",
            slug=f"orm-test-event-{suf}",
            description="Длинное описание для ограничения минимума.",
            location="Ростов",
            start_at=datetime.now(timezone.utc),
            category_id=c.id,
            organization_id=o.id,
        )
        db.add(ev)
        db.commit()
        got = db.get(Event, ev.id)
        assert got is not None
        assert got.slug == ev.slug
    finally:
        db.close()
