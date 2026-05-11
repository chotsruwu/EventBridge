import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_organizer
from app.models import Organization, User
from app.schemas import OrganizationCreate, OrganizationRead
from app.slugify import slugify

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


@router.get("/mine", response_model=list[OrganizationRead])
def list_mine(
    user: User = Depends(require_organizer),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Organization).where(Organization.owner_id == user.id).order_by(Organization.id)).all()
    return [OrganizationRead.model_validate(r) for r in rows]


@router.post("", response_model=OrganizationRead, status_code=201)
def create_organization(
    payload: OrganizationCreate,
    user: User = Depends(require_organizer),
    db: Session = Depends(get_db),
):
    raw_slug = (payload.slug or "").strip() or slugify(payload.name)
    if not re.match(r"^[a-z0-9-]+$", raw_slug):
        raise HTTPException(status_code=400, detail="Slug: только латиница, цифры и дефис")
    base = raw_slug.strip("-")
    slug = base
    n = 0
    while db.scalars(select(Organization).where(Organization.slug == slug)).first():
        n += 1
        slug = f"{base}-{n}"
    desc = (payload.description or "").strip() or None
    org = Organization(
        name=payload.name,
        slug=slug,
        description=desc,
        owner_id=user.id,
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    return OrganizationRead.model_validate(org)
