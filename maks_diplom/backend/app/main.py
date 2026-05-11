from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.bootstrap import ensure_event_categories
from app.database import Base, SessionLocal, engine
from app.middleware_authgate import AuthGateMiddleware
from app.paths import FRONTEND_DIR
from app.schema_upgrade import upgrade_legacy_schema
from app.routers import auth_api, categories_api, events_api, me_api, organizations_api, pages


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        upgrade_legacy_schema(db)
        ensure_event_categories(db)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(AuthGateMiddleware)

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")

app.include_router(pages.router)
app.include_router(auth_api.router)
app.include_router(organizations_api.router)
app.include_router(events_api.router)
app.include_router(me_api.router)
app.include_router(categories_api.router)
