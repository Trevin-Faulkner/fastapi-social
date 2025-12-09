import uuid
from typing import List, Optional

from pydantic import BaseModel


class ExperienceItem(BaseModel):
    title: str
    company: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    description: Optional[str] = None


class ProfileBase(BaseModel):
    username: str
    headline: Optional[str] = None
    bio: Optional[str] = None
    skills: List[str] = []
    goals: Optional[str] = None
    experience: List[ExperienceItem] = []
    location: Optional[str] = None
    profile_picture: Optional[str] = None


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(BaseModel):
    username: Optional[str] = None
    headline: Optional[str] = None
    bio: Optional[str] = None
    skills: Optional[List[str]] = None
    goals: Optional[str] = None
    experience: Optional[List[ExperienceItem]] = None
    location: Optional[str] = None
    profile_picture: Optional[str] = None


class ProfileOut(ProfileBase):
    user_id: uuid.UUID

    class Config:
        from_attributes = True
