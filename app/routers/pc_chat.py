import json
import logging
from contextlib import aclosing
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    WebSocketException,
    status,
)
from openai import AsyncOpenAI
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.database import SessionFactory, get_session
from app.exception import NotFoundError
from app.pagination import LimitOffsetPaginator
from app.repos.configuration import ConfigurationRepo
from app.routers.dependencies.auth_dependencies import (
    CurrentUserId,
    CurrentWebSocketIdentity,
)
from app.schemas.chat import ChatMessageEdit, ChatMessageRead
from app.services.chat import (
    ChatChangedError,
    ChatMessageNotEditableError,
    ChatMessageNotFoundError,
    ChatSessionService,
)
from app.services.chat_turn import ChatTurnService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get(
    "/configuration/{config_id}/chat",
    response_model=list[ChatMessageRead],
    tags=["configuration"],
    description="Load visible chat messages for this configuration, newest first.",
)
async def get_chat_history(
    config_id: int,
    user_id: CurrentUserId,
    db: Annotated[AsyncSession, Depends(get_session())],
    paginator: Annotated[LimitOffsetPaginator, Depends()],
) -> list[ChatMessageRead]:
    try:
        session_id = await ChatSessionService.find_owned_session_id(
            db, configuration_id=config_id, user_id=user_id
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.msg) from exc

    if session_id is None:
        return []
    chat = ChatSessionService(session_id, session_factory=SessionFactory)
    messages = await chat.get_messages(paginator, db=db)
    return [ChatMessageRead.from_message(message) for message in messages]


async def _relay_turn(
    websocket: WebSocket,
    turns: ChatTurnService,
    user_id: int,
    config_id: int,
    message: str,
    *,
    edit_position: int | None = None,
) -> None:
    try:
        async with aclosing(turns.stream(user_id, config_id, message, edit_position=edit_position)) as events:
            async for event in events:
                await websocket.send_json(event.model_dump())
    except ChatMessageNotFoundError as exc:
        await websocket.send_json({"type": "error", "code": "message_not_found", "message": exc.msg})
    except ChatMessageNotEditableError as exc:
        await websocket.send_json({"type": "error", "code": "message_not_editable", "message": str(exc)})
    except (WebSocketDisconnect, NotFoundError):
        raise
    except ChatChangedError:
        await websocket.send_json(
            {
                "type": "error",
                "code": "chat_changed",
                "message": "The chat changed while the agent was answering.",
            }
        )
    except Exception:
        logger.exception("PC builder chat turn failed")
        await websocket.send_json(
            {"type": "error", "message": "The chat turn failed. Please try again."}
        )


@router.websocket("/configuration/{config_id}/chat")
async def configuration_chat(
    websocket: WebSocket, config_id: int, identity: CurrentWebSocketIdentity
) -> None:
    user_id = identity.user_id
    async with SessionFactory() as db:
        configuration = await ConfigurationRepo(db).get_by_id(id=config_id, user_id=user_id)
        if configuration is None:
            raise WebSocketException(code=1008, reason="Configuration not found")

    if not settings.OPENAI_API_KEY:
        raise WebSocketException(code=1011, reason="OpenAI API key unavailable")

    await websocket.accept()
    async with AsyncOpenAI(api_key=settings.OPENAI_API_KEY) as client:
        turns = ChatTurnService(
            session_factory=SessionFactory,
            openai_client=client,
            elasticsearch_client=websocket.app.state.elasticsearch_client,
        )
        try:
            while True:
                message = (await websocket.receive_text()).strip()
                if not identity.is_valid():
                    await websocket.close(code=1008, reason="Invalid access token")
                    return
                if not message:
                    await websocket.send_json({"type": "error", "message": "Enter a message."})
                    continue
                edit_position = None
                try:
                    payload = json.loads(message) if message.startswith("{") else None
                except json.JSONDecodeError:
                    payload = None
                if isinstance(payload, dict) and payload.get("type") == "edit_message":
                    try:
                        edit = ChatMessageEdit.model_validate(payload)
                    except ValidationError:
                        await websocket.send_json(
                            {"type": "error", "code": "invalid_command", "message": "Invalid edit command."}
                        )
                        continue
                    message, edit_position = edit.text, edit.position
                await _relay_turn(
                    websocket, turns, user_id, config_id, message, edit_position=edit_position
                )
        except WebSocketDisconnect:
            return
        except NotFoundError:
            await websocket.close(code=1008, reason="Configuration not found")
