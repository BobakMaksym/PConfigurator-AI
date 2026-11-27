import logging
from contextlib import aclosing

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, WebSocketException
from openai import AsyncOpenAI

from app.config.settings import settings
from app.database import SessionFactory
from app.exception import NotFoundError
from app.repos.configuration import ConfigurationRepo
from app.routers.dependencies.auth_dependencies import CurrentWebSocketIdentity
from app.services.chat import ChatChangedError
from app.services.chat_turn import ChatTurnService

router = APIRouter()
logger = logging.getLogger(__name__)


async def _relay_turn(
    websocket: WebSocket, turns: ChatTurnService, user_id: int, config_id: int, message: str
) -> None:
    try:
        async with aclosing(turns.stream(user_id, config_id, message)) as events:
            async for event in events:
                await websocket.send_json(event.model_dump())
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
                await _relay_turn(websocket, turns, user_id, config_id, message)
        except WebSocketDisconnect:
            return
        except NotFoundError:
            await websocket.close(code=1008, reason="Configuration not found")
