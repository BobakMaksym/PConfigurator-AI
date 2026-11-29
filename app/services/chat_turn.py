from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Literal

import httpx
from agents import OpenAIProvider, RunConfig, Runner, RunResultStreaming
from agents.models.openai_responses import Converter
from agents.stream_events import StreamEvent
from openai import AsyncOpenAI
from openai.types.responses import ResponseFunctionToolCall, ResponseTextDeltaEvent
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ai_agents.ai_agents import pc_builder_agent
from app.ai_agents.context import AgentContext
from app.ai_agents.prompt_tools import get_current_configuration
from app.repos.chat import ChatRepository, chat_transactions
from app.repos.configuration import ConfigurationRepo
from app.repos.es_components import ElasticsearchComponentRepo
from app.services.chat import ChatSessionService
from app.services.configuration import ConfigurationService
from app.services.search_indexes.elasticsearch.es_components import (
    ElasticsearchComponentService,
)


class MessageSaved(BaseModel):
    type: Literal["message_saved"] = "message_saved"
    position: int


class TextDelta(BaseModel):
    type: Literal["text_delta"] = "text_delta"
    delta: str


class ToolCall(BaseModel):
    type: Literal["tool_call"] = "tool_call"
    id: str
    name: str
    arguments: str


class ToolResult(BaseModel):
    type: Literal["tool_result"] = "tool_result"
    id: str


class TurnDone(BaseModel):
    type: Literal["done"] = "done"


type ChatTurnEvent = MessageSaved | TextDelta | ToolCall | ToolResult | TurnDone


def _turn_event(event: StreamEvent) -> TextDelta | ToolCall | ToolResult | None:
    if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
        return TextDelta(delta=event.data.delta)
    if event.type != "run_item_stream_event":
        return None

    item = event.item
    if event.name == "tool_called" and isinstance(item.raw_item, ResponseFunctionToolCall):
        return ToolCall(
            id=item.raw_item.call_id, name=item.raw_item.name, arguments=item.raw_item.arguments
        )
    if event.name == "tool_output" and item.type == "tool_call_output_item":
        return ToolResult(id=item.raw_item["call_id"])
    return None


class ChatTurnService:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        openai_client: AsyncOpenAI,
        elasticsearch_client: httpx.AsyncClient,
    ) -> None:
        self._db = session_factory
        self._chat_transaction = chat_transactions(session_factory)
        self._client = openai_client
        self._components = ElasticsearchComponentRepo(elasticsearch_client)
        self._run_config = RunConfig(
            model_provider=OpenAIProvider(openai_client=openai_client),
            tracing_disabled=True,
        )

    def _agent_context(self, db: AsyncSession, user_id: int, config_id: int) -> AgentContext:
        repo = ConfigurationRepo(db)
        return AgentContext(
            user_id=user_id,
            configuration_id=config_id,
            configuration_service=ConfigurationService(repo),
            search_component_service=ElasticsearchComponentService(self._components, repo),
        )

    async def stream(
        self, user_id: int, config_id: int, message: str, *, edit_position: int | None = None
    ) -> AsyncGenerator[ChatTurnEvent, None]:
        async with self._db() as db:
            current = await get_current_configuration(self._agent_context(db, user_id, config_id))
            session_id = await ChatRepository(db).get_session_id(config_id)
        chat = ChatSessionService(
            session_id, transaction=self._chat_transaction, client=self._client
        )
        agent = pc_builder_agent.clone(
            instructions=f"{pc_builder_agent.instructions}\n\nПоточна збірка (YAML)\n{current}"
        )
        if edit_position is None:
            tools = Converter.convert_tools(agent.tools, [], model=agent.model).tools
            saved = await chat.start_turn(
                message, model=agent.model, instructions=agent.instructions, tools=tools
            )
        else:
            saved = await chat.edit_message(edit_position, message)
        yield MessageSaved(position=saved.position)

        async with self._db.begin() as db:
            run = Runner.run_streamed(
                agent,
                saved.context,
                context=self._agent_context(db, user_id, config_id),
                run_config=self._run_config,
                max_turns=24,
            )
            async with aclosing(self._agent_events(run)) as events:
                async for event in events:
                    yield event

            new_items = run.to_input_list(mode="normalized")[len(saved.context):]
            await chat.save_agent_turn(
                ChatRepository(db), new_items, expected_revision=saved.revision
            )

        yield TurnDone()


    @staticmethod
    async def _agent_events(run: RunResultStreaming) -> AsyncGenerator[TextDelta | ToolCall | ToolResult, None]:
        try:
            async with aclosing(run.stream_events()) as events:
                async for event in events:
                    if (update := _turn_event(event)) is not None:
                        yield update
            if not run.is_complete:
                raise RuntimeError("The agent stream ended before the run completed")
        finally:
            if not run.is_complete:
                run.cancel()
