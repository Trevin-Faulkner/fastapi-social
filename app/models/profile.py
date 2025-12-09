from sqlalchemy import Column, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class Profile(Base):
    __tablename__ = "profiles"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True)
    username = Column(String, unique=True, nullable=False)
    headline = Column(String, nullable=True)
    bio = Column(Text, nullable=True)
    skills = Column(JSONB, default=list)
    goals = Column(Text, nullable=True)
    experience = Column(JSONB, default=list)
    location = Column(String, nullable=True)
    profile_picture = Column(String, nullable=True)

    user = relationship("User", back_populates="profile")
