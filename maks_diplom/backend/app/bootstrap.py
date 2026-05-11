"""Справочные категории при первом запуске."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category

_DEFAULT_CATEGORIES = (
    ("Музыка", "music"),
    ("Образование", "education"),
    ("Искусство", "art"),
    ("Бизнес", "business"),
)


def ensure_event_categories(db: Session) -> None:
    """Категории для фильтров и формы создания события — только если таблица пуста."""
    if db.scalars(select(Category).limit(1)).first():
        return
    for name, slug in _DEFAULT_CATEGORIES:
        db.add(Category(name=name, slug=slug))
    db.commit()
