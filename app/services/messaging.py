import uuid
from typing import Dict, List

from fastapi import WebSocket
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def get_or_create_conversation(db: AsyncSession, user_a: User, user_b: User) -> Conversation:
    pair = await db.execute(
        select(Conversation).where(
            or_(
                and_(Conversation.participant_a_id == user_a.id, Conversation.participant_b_id == user_b.id),
                and_(Conversation.participant_a_id == user_b.id, Conversation.participant_b_id == user_a.id),
            )
        )
    )
    conversation = pair.scalars().first()
    if conversation:
        return conversation
    conversation = Conversation(participant_a_id=user_a.id, participant_b_id=user_b.id)
    db.add(conversation)
    await db.flush()
    await db.refresh(conversation)
    return conversation


async def create_message(
    db: AsyncSession, conversation: Conversation, sender: User, receiver: User, content: str
) -> Message:
    message = Message(
        conversation_id=conversation.id,
        sender_id=sender.id,
        receiver_id=receiver.id,
        content=content,
    )
    db.add(message)
    await db.flush()
    await db.refresh(message)
    return message


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(user_id, []).append(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket):
        if user_id in self.active_connections:
            self.active_connections[user_id] = [
                ws for ws in self.active_connections[user_id] if ws.client_state.name != "DISCONNECTED"
            ]
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                self.active_connections.pop(user_id, None)

    async def send_personal_message(self, user_id: str, message: dict):
        connections = self.active_connections.get(user_id, [])
        for connection in connections:
            await connection.send_json(message)

    async def broadcast(self, user_ids: list[str], message: dict):
        for uid in user_ids:
            await self.send_personal_message(uid, message)
