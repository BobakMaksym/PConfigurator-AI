import logging
from contextlib import aclosing

from rich import print
from agents import OpenAIProvider, RunConfig, Runner, TResponseInputItem
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, WebSocketException
from openai import AsyncOpenAI
from openai.types.responses import ResponseFunctionToolCall, ResponseTextDeltaEvent

from app.ai_agents.ai_agents import pc_builder_agent
from app.ai_agents.context import AgentContext
from app.ai_agents.prompt_tools import get_current_configuration
from app.config.settings import settings
from app.database import SessionFactory
from app.exception import NotFoundError
from app.repos.configuration import ConfigurationRepo
from app.repos.es_components import ElasticsearchComponentRepo
from app.services.configuration import ConfigurationService
from app.services.search_indexes.elasticsearch.es_components import (
    ElasticsearchComponentService,
)
from app.services.token import TokenService
from app.config.settings import settings

router = APIRouter()
logger = logging.getLogger(__name__)


@router.websocket("/configuration/{config_id}/chat")
async def configuration_chat(websocket: WebSocket, config_id: int) -> None:
    # origins = websocket.headers.getlist("origin")
    # if origins and origins != [settings.AUTH_ORIGIN]:
    #     raise WebSocketException(code=1008, reason="Invalid origin")
    # print(1111)
    # access_token = websocket.cookies.get(settings.AUTH_ACCESS_COOKIE)
    # try:
    #     print(2222)
    #     tokens = TokenService(settings)
    #     print(2222)
    # except ValueError:
    #     print(3333)
    #     raise WebSocketException(
    #         code=1011, reason="Authentication unavailable"
    #     ) from None

    # user_id = tokens.user_id(access_token) if access_token else None
    # if user_id is None:
    #     print(4444)
    #     raise WebSocketException(code=1008, reason="Invalid access token")

    user_id = 5

    async with SessionFactory() as session:
        configuration = await ConfigurationRepo(session).get_by_id(
            id=config_id, user_id=user_id
        )
        if configuration is None:
            raise WebSocketException(code=1008, reason="Configuration not found")

    api_key = settings.OPENAI_API_KEY
    if not api_key:
        raise WebSocketException(code=1011, reason="OpenAI API key unavailable")

    await websocket.accept()
    history: list[TResponseInputItem] = []
    async with AsyncOpenAI(api_key=api_key) as client:
        run_config = RunConfig(
            model_provider=OpenAIProvider(openai_client=client),
            tracing_disabled=True,
        )
        try:
            while True:
                message = (await websocket.receive_text()).strip()
                # if tokens.user_id(access_token) != user_id:
                #     await websocket.close(code=1008, reason="Access token expired")
                #     return
                # if not message:
                #     await websocket.send_json(
                #         {"type": "error", "message": "Enter a message."}
                #     )
                #     continue

                history.append({"role": "user", "content": message})
                response_parts: list[str] = []

                try:
                    async with SessionFactory.begin() as session:
                        repo = ConfigurationRepo(session)
                        context = AgentContext(
                            user_id=user_id,
                            configuration_id=config_id,
                            configuration_service=ConfigurationService(repo),
                            search_component_service=ElasticsearchComponentService(
                                ElasticsearchComponentRepo(
                                    websocket.app.state.elasticsearch_client
                                ),
                                repo,
                            ),
                        )
                        current = await get_current_configuration(context)
                        agent = pc_builder_agent.clone(
                            instructions=f"{pc_builder_agent.instructions}\n\nПоточна збірка (YAML)\n{current}"
                        )
                        run = Runner.run_streamed(
                            agent,
                            list(history),
                            context=context,
                            run_config=run_config,
                            max_turns=24,
                        )
                        try:
                            async with aclosing(run.stream_events()) as events:
                                async for event in events:
                                    if (
                                        event.type == "raw_response_event"
                                        and isinstance(
                                            event.data, ResponseTextDeltaEvent
                                        )
                                    ):
                                        response_parts.append(event.data.delta)
                                        await websocket.send_json(
                                            {
                                                "type": "text_delta",
                                                "delta": event.data.delta,
                                            }
                                        )
                                    elif event.type == "run_item_stream_event":
                                        item = event.item
                                        if event.name == "tool_called" and isinstance(
                                            item.raw_item, ResponseFunctionToolCall
                                        ):
                                            await websocket.send_json(
                                                {
                                                    "type": "tool_call",
                                                    "id": item.raw_item.call_id,
                                                    "name": item.raw_item.name,
                                                    "arguments": item.raw_item.arguments,
                                                }
                                            )
                                        elif (
                                            event.name == "tool_output"
                                            and item.type == "tool_call_output_item"
                                        ):
                                            await websocket.send_json(
                                                {
                                                    "type": "tool_result",
                                                    "id": item.raw_item["call_id"],
                                                }
                                            )
                        finally:
                            if not run.is_complete:
                                run.cancel()
                        updated_history = run.to_input_list()
                    history[:] = updated_history
                    await websocket.send_json({"type": "done"})

                    print(response_parts)

                except WebSocketDisconnect:
                    raise
                except NotFoundError:
                    await websocket.close(code=1008, reason="Configuration not found")
                    return
                except Exception:
                    logger.exception("PC builder chat turn failed")
                    if response_parts:
                        history.append(
                            {"role": "assistant", "content": "".join(response_parts)}
                        )
                    await websocket.send_json(
                        {
                            "type": "error",
                            "message": "The chat turn failed. Please try again.",
                        }
                    )
        except WebSocketDisconnect:
            return
