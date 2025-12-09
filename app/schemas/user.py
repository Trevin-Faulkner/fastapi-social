import uuid
from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.user import MembershipPlan, UserRole


class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRole
    headline: Optional[str] = None
    membership: MembershipPlan = MembershipPlan.free


class UserCreate(UserBase):
    password: str = Field(min_length=6)


class UserGoogleLogin(BaseModel):
    id_token: str
    role: Optional[UserRole] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    headline: Optional[str] = None
    membership: Optional[MembershipPlan] = None


class UserOut(UserBase):
    id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    connections_made_today: int
    connections_made_on: Optional[date]

    class Config:
        from_attributes = True
