from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from agents import TResponseInputItem
from agents.run_internal.items import normalize_input_items_for_api
from openai import AsyncOpenAI
from openai.types.responses import ToolParam

from app.exception import NotFoundError
from app.pagination import BasePaginator

if TYPE_CHECKING:
    from app.repos.chat import ChatMessageRecord, ChatRepository, ChatTransaction

COMPACTION_THRESHOLD = 50_000


class ChatMessageNotFoundError(NotFoundError):
    pass


class ChatMessageNotEditableError(ValueError):
    pass


def _edit_user_text(item: dict, new_text: str) -> dict:
    if item.get("role") != "user":
        raise ChatMessageNotEditableError("Only user text messages can be edited")

    content = item.get("content")
    if isinstance(content, str):
        return {**item, "content": new_text}
    if isinstance(content, list) and content and all(
        isinstance(part, dict) and part.get("type") == "input_text" for part in content
    ):
        return {**item, "content": [{"type": "input_text", "text": new_text}]}
    raise ChatMessageNotEditableError("Only user text messages can be edited")


class ChatChangedError(Exception):
    """The chat changed while the agent was answering."""


@dataclass(frozen=True)
class SavedUserMessage:
    position: int
    revision: int
    context: list[TResponseInputItem]


class ChatSessionService:
    """Coordinate history, context preparation and versioned chat writes."""

    def __init__(
        self,
        session_id: int,
        *,
        transaction: ChatTransaction,
        client: AsyncOpenAI | None = None,
    ) -> None:
        self.session_id = session_id
        self._transaction = transaction
        self._client = client

    async def get_context(self) -> list[TResponseInputItem]:
        async with self._transaction() as chat:
            return await chat.read_context(self.session_id)

    async def get_messages(
        self, paginator: BasePaginator | None = None
    ) -> list[ChatMessageRecord]:
        async with self._transaction() as chat:
            return await chat.get_messages(self.session_id, paginator)

    async def start_turn(
        self,
        text: str,
        *,
        model: str,
        instructions: str | None = None,
        tools: Sequence[ToolParam] = (),
    ) -> SavedUserMessage:
        incoming: TResponseInputItem = {"role": "user", "content": text}
        while True:
            async with self._transaction() as chat:
                revision = await chat.lock_revision(self.session_id)
                if revision is None:
                    raise NotFoundError("Chat not found")
                context = await chat.read_context(self.session_id)

            compacted = await self._compact_if_needed(
                context, incoming, model=model, instructions=instructions, tools=tools
            )

            async with self._transaction() as chat:
                current_revision = await chat.lock_revision(self.session_id)
                if current_revision is None:
                    raise NotFoundError("Chat not found")
                if current_revision != revision:
                    continue

                if compacted is not None:
                    await chat.replace_context(self.session_id, compacted)
                    context = compacted

                (position,) = await chat.append_items(self.session_id, [incoming])
                revision = await chat.advance_revision(self.session_id)
                return SavedUserMessage(position, revision, [*context, incoming])

    async def _compact_if_needed(
        self,
        context: list[TResponseInputItem],
        incoming: TResponseInputItem,
        *,
        model: str,
        instructions: str | None,
        tools: Sequence[ToolParam],
    ) -> list[TResponseInputItem] | None:
        if not context:
            return None
        if self._client is None:
            raise ValueError("An OpenAI client is required to start a turn with existing context")

        api_context = normalize_input_items_for_api(context)
        usage = await self._client.responses.input_tokens.count(
            model=model, instructions=instructions, tools=tools, input=[*api_context, incoming]
        )
        if usage.input_tokens <= COMPACTION_THRESHOLD:
            return None

        result = await self._client.responses.compact(model=model, input=api_context)
        output = [item.model_dump(mode="json", exclude_unset=True) for item in result.output]
        if not any(item.get("type") == "compaction" for item in output):
            raise ValueError("OpenAI returned no compaction item")
        return cast(list[TResponseInputItem], output)

    async def save_agent_turn(
        self,
        chat: ChatRepository,
        items: list[TResponseInputItem],
        *,
        expected_revision: int,
    ) -> None:
        """Write a complete agent turn in the caller's transaction."""
        if await chat.lock_revision(self.session_id) != expected_revision:
            raise ChatChangedError("The chat changed while the agent was answering")
        await chat.append_items(self.session_id, items)
        await chat.advance_revision(self.session_id)

    async def edit_message(self, position: int, new_msg: str) -> SavedUserMessage:
        async with self._transaction() as chat:
            if await chat.lock_revision(self.session_id) is None:
                raise ChatMessageNotFoundError("Chat message not found")
            item = await chat.get_visible_item(self.session_id, position)
            if item is None:
                raise ChatMessageNotFoundError("Chat message not found")

            await chat.edit_and_truncate(self.session_id, position, _edit_user_text(item, new_msg))
            revision = await chat.advance_revision(self.session_id)
            context = await chat.read_context(self.session_id)
            return SavedUserMessage(position, revision, context)

    async def delete_message(self, position: int) -> None:
        async with self._transaction() as chat:
            if await chat.lock_revision(self.session_id) is None or not await chat.delete_message(
                self.session_id, position
            ):
                raise ChatMessageNotFoundError("Chat message not found")
            await chat.advance_revision(self.session_id)

    async def clear_session(self) -> None:
        async with self._transaction() as chat:
            if await chat.lock_revision(self.session_id) is not None:
                await chat.clear_messages(self.session_id)
                await chat.advance_revision(self.session_id)
