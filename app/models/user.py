import enum
import uuid
from datetime import datetime, date
from typing import Optional

from sqlalchemy import Boolean, Column, Date, DateTime, Enum, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class UserRole(str, enum.Enum):
    client = "client"
    developer = "developer"


class MembershipPlan(str, enum.Enum):
    free = "free"
    plus = "plus"
    pro = "pro"

    @property
    def daily_limit(self) -> Optional[int]:
        if self is MembershipPlan.free:
            return 2
        if self is MembershipPlan.plus:
            return 5
        return None


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("email", name="uq_users_email"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=True)
    google_sub = Column(String, nullable=True)
    headline = Column(String, nullable=True)
    role = Column(Enum(UserRole), nullable=False)
    membership = Column(Enum(MembershipPlan), default=MembershipPlan.free, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    connections_made_on = Column(Date, nullable=True)
    connections_made_today = Column(Integer, default=0, nullable=False)

    profile = relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    sent_connections = relationship(
        "Connection",
        back_populates="requester",
        foreign_keys="Connection.requester_id",
        cascade="all, delete-orphan",
    )
    received_connections = relationship(
        "Connection",
        back_populates="target",
        foreign_keys="Connection.target_id",
        cascade="all, delete-orphan",
    )
    sent_messages = relationship("Message", back_populates="sender", foreign_keys="Message.sender_id")
    received_messages = relationship("Message", back_populates="receiver", foreign_keys="Message.receiver_id")
    conversations_a = relationship(
        "Conversation", back_populates="participant_a", foreign_keys="Conversation.participant_a_id"
    )
    conversations_b = relationship(
        "Conversation", back_populates="participant_b", foreign_keys="Conversation.participant_b_id"
    )
