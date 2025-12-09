import uuid
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.db.session import get_db
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.schemas.message import ConversationOut, ConversationWithMessages, MessageCreate, MessageOut
from app.services.messaging import ConnectionManager, create_message, get_or_create_conversation

router = APIRouter()
manager = ConnectionManager()


def _conversation_accessible(user: User, conversation: Conversation) -> bool:
    return user.id in (conversation.participant_a_id, conversation.participant_b_id)


@router.get("", response_model=List[ConversationOut])
async def list_conversations(
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(Conversation).where(
            or_(Conversation.participant_a_id == current_user.id, Conversation.participant_b_id == current_user.id)
        )
    )
    conversations = result.scalars().all()
    return conversations


@router.get("/{conversation_id}", response_model=ConversationWithMessages)
async def get_conversation(
    conversation_id: str,
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    conversation = await db.get(Conversation, conversation_id)
    if not conversation or not _conversation_accessible(current_user, conversation):
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = await db.execute(select(Message).where(Message.conversation_id == conversation.id))
    return ConversationWithMessages(
        id=conversation.id,
        participant_a_id=conversation.participant_a_id,
        participant_b_id=conversation.participant_b_id,
        created_at=conversation.created_at,
        messages=messages.scalars().all(),
    )


@router.post("", response_model=MessageOut)
async def send_message(
    payload: MessageCreate,
    current_user: Annotated[User, Depends(deps.get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    receiver = await db.get(User, payload.receiver_id)
    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")

    if receiver.role == current_user.role:
        raise HTTPException(status_code=403, detail="Messaging is restricted to opposite roles only")

    conversation = None
    if payload.conversation_id:
        conversation = await db.get(Conversation, payload.conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = await get_or_create_conversation(db, current_user, receiver)

    message = await create_message(db, conversation, current_user, receiver, payload.content)
    await db.commit()
    await db.refresh(message)

    await manager.broadcast(
        [str(current_user.id), str(receiver.id)],
        {
            "type": "message",
            "conversation_id": str(conversation.id),
            "from": str(current_user.id),
            "to": str(receiver.id),
            "content": message.content,
            "message_id": str(message.id),
            "created_at": message.created_at.isoformat(),
        },
    )
    return message


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str, db: Annotated[AsyncSession, Depends(get_db)]):
    from app.core.security import decode_token

    payload = decode_token(token)
    if not payload:
        await websocket.close()
        return
    user_id = payload.get("sub")
    await manager.connect(user_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            receiver_id = data.get("receiver_id")
            content = data.get("content")
            if not receiver_id or not content:
                continue
            sender = await db.get(User, user_id)
            receiver = await db.get(User, receiver_id)
            if not receiver or not sender:
                continue
            conversation = await get_or_create_conversation(db, sender, receiver)
            message = await create_message(db, conversation, sender, receiver, content)
            await db.commit()
            await db.refresh(message)
            await manager.broadcast(
                [str(sender.id), str(receiver.id)],
                {
                    "type": "message",
                    "conversation_id": str(conversation.id),
                    "from": str(sender.id),
                    "to": str(receiver.id),
                    "content": message.content,
                    "message_id": str(message.id),
                    "created_at": message.created_at.isoformat(),
                },
            )
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
