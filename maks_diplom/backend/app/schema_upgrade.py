"""
Дополнение схемы БД до актуальной модели (create_all не меняет существующие таблицы).

Нужно при обновлении кода на PostgreSQL, где осталась старая таблица events без
organization_id, details и т.д.
"""

from __future__ import annotations

import secrets

from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session

from app.auth_utils import hash_password
from app.models import Organization, User, UserRole


def _dialect_name(session: Session) -> str:
    return session.get_bind().dialect.name


def _events_columns(session: Session) -> set[str]:
    insp = inspect(session.get_bind())
    if "events" not in insp.get_table_names():
        return set()
    return {c["name"] for c in insp.get_columns("events")}


def _exec(session: Session, sql: str) -> None:
    session.execute(text(sql))


def _ensure_migration_org(session: Session) -> int:
    """Организация для привязки старых событий без организатора."""
    existing = session.scalars(select(Organization).where(Organization.slug == "legacy-system-import")).first()
    if existing:
        return existing.id

    user = session.scalars(select(User).where(User.email == "system-migration@example.com")).first()
    if not user:
        user = User(
            email="system-migration@example.com",
            username="system_migration",
            password_hash=hash_password("!" + secrets.token_urlsafe(24)),
            role=UserRole.organizer,
        )
        session.add(user)
        session.flush()

    org = Organization(
        name="Импорт (служебная организация)",
        slug="legacy-system-import",
        description="Создана автоматически при миграции схемы для старых мероприятий.",
        owner_id=user.id,
    )
    session.add(org)
    session.flush()
    return org.id


def upgrade_legacy_schema(session: Session) -> None:
    dialect = _dialect_name(session)
    if dialect not in ("postgresql", "sqlite"):
        return

    cols = _events_columns(session)
    if not cols:
        return

    if dialect == "postgresql":
        _upgrade_postgresql(session, cols)
    else:
        _upgrade_sqlite(session, cols)

    session.commit()


def _upgrade_postgresql(session: Session, cols: set[str]) -> None:
    # Новые текстовые / служебные колонки
    extras = [
        ("details", "TEXT"),
        ("program", "TEXT"),
        ("venue_info", "TEXT"),
        ("contact_email", "VARCHAR(255)"),
    ]
    for name, typ in extras:
        if name not in cols:
            _exec(session, f"ALTER TABLE events ADD COLUMN IF NOT EXISTS {name} {typ}")
            cols.add(name)

    if "created_at" not in cols:
        _exec(
            session,
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ "
            "DEFAULT NOW() NOT NULL",
        )
        _exec(session, "UPDATE events SET created_at = NOW() WHERE created_at IS NULL")
        cols.add("created_at")

    if "organization_id" in cols:
        n = session.execute(text("SELECT COUNT(*) FROM events WHERE organization_id IS NULL")).scalar()
        if n and int(n) > 0:
            org_id = _ensure_migration_org(session)
            _exec(
                session,
                f"UPDATE events SET organization_id = {int(org_id)} WHERE organization_id IS NULL",
            )
            _exec(session, "ALTER TABLE events ALTER COLUMN organization_id SET NOT NULL")
        return

    _exec(session, "ALTER TABLE events ADD COLUMN organization_id INTEGER")
    org_id = _ensure_migration_org(session)
    _exec(session, f"UPDATE events SET organization_id = {int(org_id)} WHERE organization_id IS NULL")
    _exec(session, "ALTER TABLE events ALTER COLUMN organization_id SET NOT NULL")
    _exec(
        session,
        """
DO $mig$
BEGIN
  ALTER TABLE events ADD CONSTRAINT fk_events_organization_id_events
    FOREIGN KEY (organization_id) REFERENCES organizations(id);
EXCEPTION
  WHEN duplicate_object THEN NULL;
END $mig$;
""",
    )


def _upgrade_sqlite(session: Session, cols: set[str]) -> None:
    for name, typ in (
        ("details", "TEXT"),
        ("program", "TEXT"),
        ("venue_info", "TEXT"),
        ("contact_email", "VARCHAR(255)"),
    ):
        if name not in cols:
            _exec(session, f"ALTER TABLE events ADD COLUMN {name} {typ}")
            cols.add(name)

    if "created_at" not in cols:
        _exec(session, "ALTER TABLE events ADD COLUMN created_at TIMESTAMP")
        _exec(session, "UPDATE events SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
        cols.add("created_at")

    if "organization_id" in cols:
        return

    _exec(session, "ALTER TABLE events ADD COLUMN organization_id INTEGER")
    session.flush()
    org_id = _ensure_migration_org(session)
    _exec(session, f"UPDATE events SET organization_id = {int(org_id)} WHERE organization_id IS NULL")
