import uuid
from datetime import datetime
from typing import List

from pydantic import BaseModel
from app.schemas.user import UserOut
from app.models.connection import ConnectionStatus


class ConnectionOut(BaseModel):
    id: uuid.UUID
    requester_id: uuid.UUID
    target_id: uuid.UUID
    status: ConnectionStatus
    created_at: datetime | None
    responded_at: datetime | None = None

    class Config:
        from_attributes = True


class ConnectionList(BaseModel):
    total: int
    items: List[ConnectionOut]


class DiscoverList(BaseModel):
    total: int
    users: List[UserOut]
