from datetime import datetime, timedelta
from typing import Optional

from pydantic import BaseModel, EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime


class TokenPayload(BaseModel):
    sub: str
    exp: int
    role: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    token: Token
    user_id: str
    role: str
    membership: str


class DailyLimit(BaseModel):
    limit: Optional[int]
    used: int
    remaining: Optional[int]
