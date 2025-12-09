from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.db.session import get_db
from app.models.connection import Connection, ConnectionStatus
from app.models.user import User
from app.schemas.connection import ConnectionList, ConnectionOut, DiscoverList
from app.schemas.user import UserOut
from app.schemas.auth import DailyLimit
from app.services.connections import create_connection, ensure_daily_limit, list_other_role_users, respond_connection

router = APIRouter()


@router.get("/discover", response_model=DiscoverList)
async def discover(
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    search: Optional[str] = Query(None),
    limit: int = Query(20, le=50),
    offset: int = Query(0, ge=0),
):
    total, users = await list_other_role_users(db, current_user, search=search, limit=limit, offset=offset)
    user_out = [UserOut.model_validate(u) for u in users]
    return DiscoverList(total=total, users=user_out)


@router.post("/{target_id}", response_model=ConnectionOut, status_code=status.HTTP_201_CREATED)
async def connect(
    target_id: str,
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    target = await db.get(User, target_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")

    connection = await create_connection(db, requester=current_user, target=target)
    await db.commit()
    await db.refresh(connection)
    return connection


@router.get("/my", response_model=ConnectionList)
async def my_connections(current_user: Annotated[User, Depends(deps.get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(
        select(Connection).where(
            (Connection.requester_id == current_user.id) | (Connection.target_id == current_user.id)
        )
    )
    items = [conn for conn in result.scalars().all() if conn.status == ConnectionStatus.accepted]
    return ConnectionList(total=len(items), items=items)


@router.get("/requests", response_model=ConnectionList)
async def my_requests(current_user: Annotated[User, Depends(deps.get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(
        select(Connection).where(Connection.target_id == current_user.id, Connection.status == ConnectionStatus.pending)
    )
    items = result.scalars().all()
    return ConnectionList(total=len(items), items=items)


@router.post("/{connection_id}/accept", response_model=ConnectionOut)
async def accept_request(
    connection_id: str,
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    connection = await db.get(Connection, connection_id)
    if not connection:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")
    connection = await respond_connection(db, connection, current_user, accept=True)
    await db.commit()
    await db.refresh(connection)
    return connection


@router.post("/{connection_id}/decline", response_model=ConnectionOut)
async def decline_request(
    connection_id: str,
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    connection = await db.get(Connection, connection_id)
    if not connection:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")
    connection = await respond_connection(db, connection, current_user, accept=False)
    await db.commit()
    await db.refresh(connection)
    return connection


@router.get("/limit", response_model=DailyLimit)
async def check_limit(
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await ensure_daily_limit(current_user)
    await db.commit()
    return DailyLimit(
        limit=current_user.membership.daily_limit,
        used=current_user.connections_made_today,
        remaining=None
        if current_user.membership.daily_limit is None
        else current_user.membership.daily_limit - (current_user.connections_made_today or 0),
    )
