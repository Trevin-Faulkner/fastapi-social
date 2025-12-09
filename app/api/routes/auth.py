import re
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.core.config import get_settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.session import get_db
from app.models.profile import Profile
from app.models.user import MembershipPlan, User, UserRole
from app.schemas.auth import LoginRequest, LoginResponse, Token, DailyLimit
from app.schemas.user import UserCreate, UserGoogleLogin, UserOut

settings = get_settings()
router = APIRouter()


def _daily_limit(user: User) -> DailyLimit:
    limit = user.membership.daily_limit
    used = user.connections_made_today or 0
    remaining = None if limit is None else max(limit - used, 0)
    return DailyLimit(limit=limit, used=used, remaining=remaining)

async def _create_profile_if_missing(db: AsyncSession, user: User) -> Profile:
    existing_profile = await db.get(Profile, user.id)
    if existing_profile:
        return existing_profile

    # base_username = re.sub(r"[^a-zA-Z0-9]+", "-", (user.email.split("@")[0] or "user")).strip("-").lower() or "user"
    # candidate = base_username
    # suffix = 1
    # while True:
    #     check = await db.execute(select(Profile).where(Profile.username == candidate))
    #     if not check.scalars().first():
    #         break
    #     suffix += 1
    #     candidate = f"{base_username}-{suffix}"
    candidate = user.full_name

    profile = Profile(
        user_id=user.id,
        username=candidate,
        headline=user.headline or f"{user.role.value.title()} on ConnectPro",
        bio=None,
        skills=[],
        experience=[],
        location=None,
        goals=None,
    )
    db.add(profile)
    # await db.flush()
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register_user(user_in: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    existing = await db.execute(select(User).where(User.email == user_in.email))
    if existing.scalars().first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        role=user_in.role,
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(user)
    await db.flush()
    await _create_profile_if_missing(db, user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=LoginResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalars().first()
    if not user or not user.hashed_password or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token, expires_at = create_access_token(str(user.id), user.role.value)
    return LoginResponse(token=Token(access_token=token, expires_at=expires_at), user_id=str(user.id), role=user.role.value, membership=user.membership.value)


@router.post("/google", response_model=LoginResponse)
async def google_login(payload: UserGoogleLogin, db: Annotated[AsyncSession, Depends(get_db)]):
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Google login not configured in this environment"
        )

    try:
        idinfo = id_token.verify_oauth2_token(payload.id_token, google_requests.Request(), settings.google_client_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google token")

    google_sub = idinfo["sub"]
    email = idinfo.get("email")
    full_name = idinfo.get("name")

    result = await db.execute(select(User).where(User.google_sub == google_sub))
    user = result.scalars().first()
    if not user:
        result_email = await db.execute(select(User).where(User.email == email))
        user = result_email.scalars().first()
        if user:
            user.google_sub = google_sub
        else:
            user = User(
                email=email,
                full_name=full_name,
                google_sub=google_sub,
                role=payload.role or UserRole.client,
                membership=MembershipPlan.free,
                hashed_password=None,
            )
            db.add(user)
    await db.flush()
    await _create_profile_if_missing(db, user)
    await db.commit()
    await db.refresh(user)
    token, expires_at = create_access_token(str(user.id), user.role.value)
    return LoginResponse(token=Token(access_token=token, expires_at=expires_at), user_id=str(user.id), role=user.role.value, membership=user.membership.value)


@router.get("/me", response_model=UserOut)
async def get_me(current_user: Annotated[User, Depends(deps.get_current_user)]):
    return current_user


@router.get("/me/daily-limit", response_model=DailyLimit)
async def get_daily_limit(current_user: Annotated[User, Depends(deps.get_current_user)]):
    return _daily_limit(current_user)
