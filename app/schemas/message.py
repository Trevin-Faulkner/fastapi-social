import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ConversationOut(BaseModel):
    id: uuid.UUID
    participant_a_id: uuid.UUID
    participant_b_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


class MessageBase(BaseModel):
    content: str = Field(min_length=1)


class MessageCreate(MessageBase):
    receiver_id: uuid.UUID
    conversation_id: Optional[uuid.UUID] = None


class MessageOut(MessageBase):
    id: uuid.UUID
    sender_id: uuid.UUID
    receiver_id: uuid.UUID
    conversation_id: uuid.UUID
    created_at: datetime
    read_at: Optional[datetime]

    class Config:
        from_attributes = True


class ConversationWithMessages(ConversationOut):
    messages: List[MessageOut] = []
