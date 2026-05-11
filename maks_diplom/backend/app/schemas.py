from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str


class UserRoleSchema(str, Enum):
    attendee = "attendee"
    organizer = "organizer"


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: UserRoleSchema


class UserMe(UserPublic):
    email: EmailStr


class RegisterAttendee(BaseModel):
    email: EmailStr
    username: str = Field(min_length=2, max_length=80, pattern=r"^[\w.-]+$")
    password: str = Field(min_length=8, max_length=128)


class RegisterOrganizer(BaseModel):
    email: EmailStr
    username: str = Field(min_length=2, max_length=80, pattern=r"^[\w.-]+$")
    password: str = Field(min_length=8, max_length=128)


class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None
    owner_id: int


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str | None = Field(default=None, max_length=160)
    description: str | None = Field(default=None, max_length=4000)


class OrganizationReadBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    slug: str
    description: str
    details: str | None
    program: str | None
    venue_info: str | None
    location: str
    start_at: datetime
    end_at: datetime | None
    category_id: int
    organization_id: int
    contact_email: str | None
    category: CategoryRead | None = None
    organization: OrganizationReadBrief | None = None
    registration_count: int = 0


class EventCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    slug: str = Field(min_length=3, max_length=255, pattern=r"^[a-z0-9-]+$")
    description: str = Field(min_length=10)
    details: str | None = None
    program: str | None = None
    venue_info: str | None = None
    location: str = Field(min_length=3, max_length=255)
    start_at: datetime
    end_at: datetime | None = None
    category_id: int = Field(ge=1)
    organization_id: int = Field(ge=1)
    contact_email: EmailStr | None = None


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    slug: str | None = Field(default=None, min_length=3, max_length=255, pattern=r"^[a-z0-9-]+$")
    description: str | None = Field(default=None, min_length=10)
    details: str | None = None
    program: str | None = None
    venue_info: str | None = None
    location: str | None = Field(default=None, min_length=3, max_length=255)
    start_at: datetime | None = None
    end_at: datetime | None = None
    category_id: int | None = Field(default=None, ge=1)
    contact_email: EmailStr | None = None


class RegistrationResult(BaseModel):
    ok: bool
    message: str


class MyRegistrationItem(BaseModel):
    registered_at: datetime
    event: EventRead


class EventGuestRow(BaseModel):
    username: str
    email: EmailStr
    registered_at: datetime
