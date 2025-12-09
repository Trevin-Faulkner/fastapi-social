from datetime import date, datetime
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.connection import Connection, ConnectionStatus
from app.models.user import MembershipPlan, User, UserRole


async def ensure_daily_limit(user: User) -> None:
    today = date.today()
    if user.membership.daily_limit is None:
        return

    if user.connections_made_on != today:
        user.connections_made_on = today
        user.connections_made_today = 0

    if user.connections_made_today >= user.membership.daily_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily connection limit reached for {user.membership.value} plan",
        )


async def list_other_role_users(
    db: AsyncSession, user: User, search: Optional[str] = None, limit: int = 20, offset: int = 0
):
    target_role = UserRole.developer if user.role == UserRole.client else UserRole.client
    query = select(User).where(User.role == target_role)
    if search:
        like = f"%{search.lower()}%"
        query = query.where(func.lower(User.full_name).like(like))
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(query.limit(limit).offset(offset))
    return total or 0, result.scalars().all()


async def create_connection(db: AsyncSession, requester: User, target: User) -> Connection:
    if requester.id == target.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot connect to yourself")
    if requester.role == target.role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can connect with the other role only")

    await ensure_daily_limit(requester)

    existing = await db.execute(
        select(Connection).where(
            or_(
                and_(Connection.requester_id == requester.id, Connection.target_id == target.id),
                and_(Connection.requester_id == target.id, Connection.target_id == requester.id),
            )
        )
    )
    conn = existing.scalars().first()
    if conn:
        if conn.status == ConnectionStatus.pending and conn.target_id == requester.id:
            # auto-accept if target tries to connect back
            conn.status = ConnectionStatus.accepted
            conn.responded_at = datetime.utcnow()
            return conn
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already connected or pending")

    connection = Connection(requester_id=requester.id, target_id=target.id, status=ConnectionStatus.pending)
    db.add(connection)
    requester.connections_made_on = date.today()
    requester.connections_made_today = (requester.connections_made_today or 0) + 1
    return connection


async def respond_connection(db: AsyncSession, connection: Connection, user: User, accept: bool) -> Connection:
    if connection.target_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot respond to this request")
    if connection.status != ConnectionStatus.pending:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Request already handled")
    connection.status = ConnectionStatus.accepted if accept else ConnectionStatus.declined
    connection.responded_at = datetime.utcnow()
    await db.flush()
    return connection
