from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.jwt_auth import clear_auth_cookie, get_user_from_request
from app.models import Event, User, UserRole
from app.paths import FRONTEND_DIR

router = APIRouter(tags=["pages"])

templates = Jinja2Templates(directory=str(FRONTEND_DIR / "templates"))


def _current_user(request: Request, db: Session) -> User | None:
    return get_user_from_request(request, db)


def _base_ctx(
    request: Request,
    db: Session,
    title: str,
    description: str,
    og_url: str,
    *,
    active: str = "",
):
    base = str(request.base_url).rstrip("/")
    return {
        "request": request,
        "meta_title": title,
        "meta_description": description,
        "og_title": title,
        "og_description": description,
        "og_url": og_url,
        "og_type": "website",
        "og_image": f"{base}/static/images/og-default.svg",
        "now_year": datetime.now().year,
        "active": active,
        "current_user": _current_user(request, db),
    }


@router.get("/", response_class=HTMLResponse)
def page_home(request: Request, db: Session = Depends(get_db)):
    upcoming = db.scalars(
        select(Event)
        .options(joinedload(Event.category), joinedload(Event.organization))
        .order_by(Event.start_at.asc())
        .limit(8)
    ).all()
    ctx = _base_ctx(
        request,
        db,
        "EventBridge — афиша Ростова-на-Дону",
        "Находите встречи по душе или публикуйте свои — без суеты и лишних чатов.",
        str(request.base_url).rstrip("/") + "/",
        active="home",
    )
    ctx["upcoming"] = list(upcoming)
    return templates.TemplateResponse(request, "index.html", ctx)


@router.get("/events", response_class=HTMLResponse)
def page_events(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(
        request,
        db,
        "Афиша — EventBridge",
        "Поиск по словам и настроению: концерты, лекции, клубы и городские встречи.",
        str(request.base_url).rstrip("/") + "/events",
        active="events",
    )
    return templates.TemplateResponse(request, "events.html", ctx)


@router.get("/events/{slug}", response_class=HTMLResponse)
def page_event_detail(request: Request, slug: str, db: Session = Depends(get_db)):
    ev = db.scalars(
        select(Event)
        .options(joinedload(Event.category), joinedload(Event.organization))
        .where(Event.slug == slug)
    ).first()
    if not ev:
        ctx = _base_ctx(
            request,
            db,
            "Событие не найдено — EventBridge",
            "Возможно, анонс сняли или ссылка устарела — загляните в общую афишу.",
            str(request.url),
            active="events",
        )
        return templates.TemplateResponse(request, "404_event.html", ctx, status_code=404)
    title = f"{ev.title} — EventBridge"
    desc = (ev.description[:155] + "…") if len(ev.description) > 155 else ev.description
    ctx = _base_ctx(request, db, title, desc, str(request.url), active="events")
    ctx["event"] = ev
    ctx["og_type"] = "article"
    return templates.TemplateResponse(request, "event_detail.html", ctx)


@router.get("/about", response_class=HTMLResponse)
def page_about(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(
        request,
        db,
        "О проекте EventBridge",
        "Зачем мы собираем городскую афишу и как с нами удобно и зрителям, и авторам встреч.",
        str(request.base_url).rstrip("/") + "/about",
        active="about",
    )
    return templates.TemplateResponse(request, "about.html", ctx)


@router.get("/contacts", response_class=HTMLResponse)
def page_contacts(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(
        request,
        db,
        "Контакты — EventBridge",
        "Написать команде EventBridge: идеи, вопросы, партнёрство — Ростов-на-Дону.",
        str(request.base_url).rstrip("/") + "/contacts",
        active="contacts",
    )
    return templates.TemplateResponse(request, "contacts.html", ctx)


@router.get("/register", response_class=HTMLResponse)
def page_register(request: Request, db: Session = Depends(get_db)):
    if _current_user(request, db):
        return RedirectResponse(url="/", status_code=302)
    ctx = _base_ctx(
        request,
        db,
        "Регистрация — EventBridge",
        "Почта, имя и пароль — и вы в афише как зритель или как тот, кто зовёт людей на встречи.",
        str(request.base_url).rstrip("/") + "/register",
        active="register",
    )
    return templates.TemplateResponse(request, "register.html", ctx)


@router.get("/register/attendee", response_class=HTMLResponse)
def page_register_attendee_redirect():
    return RedirectResponse(url="/register", status_code=302)


@router.get("/register/organizer", response_class=HTMLResponse)
def page_register_organizer_redirect():
    return RedirectResponse(url="/register", status_code=302)


@router.get("/login", response_class=HTMLResponse)
def page_login(request: Request, db: Session = Depends(get_db)):
    if _current_user(request, db):
        return RedirectResponse(url="/", status_code=302)
    ctx = _base_ctx(
        request,
        db,
        "Вход — EventBridge",
        "С возвращением: войдите по почте и паролю, чтобы снова увидеть избранное.",
        str(request.base_url).rstrip("/") + "/login",
        active="login",
    )
    return templates.TemplateResponse(request, "login.html", ctx)


@router.get("/organization/new", response_class=HTMLResponse)
def page_organization_new(request: Request, db: Session = Depends(get_db)):
    u = _current_user(request, db)
    if not u or u.role != UserRole.organizer:
        return RedirectResponse(url="/register?next=/organization/new", status_code=302)
    ctx = _base_ctx(
        request,
        db,
        "Новая площадка — EventBridge",
        "Назовите свою команду или место — и можно выкладывать первый анонс в общую афишу.",
        str(request.base_url).rstrip("/") + "/organization/new",
        active="org",
    )
    return templates.TemplateResponse(request, "organization_new.html", ctx)


@router.post("/logout")
def logout_page():
    resp = RedirectResponse(url="/register", status_code=302)
    clear_auth_cookie(resp)
    return resp


@router.get("/cabinet", response_class=HTMLResponse)
def page_cabinet(request: Request, db: Session = Depends(get_db)):
    u = _current_user(request, db)
    if not u:
        return RedirectResponse(url="/register?next=/cabinet", status_code=302)
    if u.role != UserRole.organizer:
        return RedirectResponse(url="/", status_code=302)
    ctx = _base_ctx(
        request,
        db,
        "Кабинет — EventBridge",
        "Ваш пульт от афиши: организации, даты и тексты событий в одном месте.",
        str(request.base_url).rstrip("/") + "/cabinet",
        active="cabinet",
    )
    return templates.TemplateResponse(request, "cabinet.html", ctx)


@router.get("/my", response_class=HTMLResponse)
def page_my(request: Request, db: Session = Depends(get_db)):
    u = _current_user(request, db)
    if not u:
        return RedirectResponse(url="/register?next=/my", status_code=302)
    ctx = _base_ctx(
        request,
        db,
        "Мои записи — EventBridge",
        "События, на которые вы записались: даты, места и файл для календаря.",
        str(request.base_url).rstrip("/") + "/my",
        active="my",
    )
    return templates.TemplateResponse(request, "my.html", ctx)


@router.get("/admin", response_class=HTMLResponse)
def page_admin_redirect():
    return RedirectResponse(url="/cabinet", status_code=302)
