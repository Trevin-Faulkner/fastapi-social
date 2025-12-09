import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("participant_a_id", "participant_b_id", name="uq_conversation_pair"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    participant_a_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    participant_b_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    participant_a = relationship("User", foreign_keys=[participant_a_id], back_populates="conversations_a")
    participant_b = relationship("User", foreign_keys=[participant_b_id], back_populates="conversations_b")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
