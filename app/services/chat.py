from collections.abc import Sequence
from contextlib import nullcontext
from dataclasses import dataclass
from typing import cast

from agents import TResponseInputItem
from agents.run_internal.items import normalize_input_items_for_api
from openai import AsyncOpenAI
from openai.types.responses import ToolParam
from sqlalchemy import Delete, Select, delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.exception import NotFoundError
from app.models.chat import (
    AgentMessageModel,
    AgentSessionModel,
    ChatMessageModel,
)
from app.models.configuration import BuildModel
from app.pagination import BasePaginator, LimitOffsetPaginator

COMPACTION_THRESHOLD = 50_000
VISIBLE_TYPES = ("user_message", "assistant_message")


def get_item_type(item: TResponseInputItem) -> str:
    item_type = item.get("type", "message")
    return f"{item['role']}_message" if item_type == "message" else item_type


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
    """Persist a session's agent context and its user-visible chat history."""

    def __init__(
        self,
        session_id: int,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        client: AsyncOpenAI | None = None,
    ) -> None:
        self.session_id = session_id
        self._db = session_factory
        self._client = client

    @staticmethod
    async def create(db: AsyncSession, *, configuration_id: int) -> None:
        await db.execute(insert(AgentSessionModel).values(configuration_id=configuration_id))

    @staticmethod
    async def get_session_id(db: AsyncSession, configuration_id: int) -> int:
        session_id = await db.scalar(
            select(AgentSessionModel.id).where(
                AgentSessionModel.configuration_id == configuration_id
            )
        )
        if session_id is None:
            raise NotFoundError("Chat not found")
        return session_id

    @staticmethod
    async def find_owned_session_id(
        db: AsyncSession, *, configuration_id: int, user_id: int
    ) -> int | None:
        stmt = (
            select(AgentSessionModel.id)
            .select_from(BuildModel)
            .outerjoin(
                AgentSessionModel, AgentSessionModel.configuration_id == BuildModel.id
            )
            .where(BuildModel.id == configuration_id, BuildModel.user_id == user_id)
        )
        result = await db.execute(stmt)
        row = result.one_or_none()
        if row is None:
            raise NotFoundError(f"Configuration id={configuration_id} not found")
        return row[0]

    async def _lock_chat(self, db: AsyncSession) -> AgentSessionModel | None:
        return await db.scalar(
            select(AgentSessionModel)
            .where(AgentSessionModel.id == self.session_id)
            .with_for_update()
        )

    def _context(self) -> Select[tuple[AgentMessageModel]]:
        return select(AgentMessageModel).where(
            AgentMessageModel.agent_session_id == self.session_id
        )

    def _history(self) -> Select[tuple[ChatMessageModel]]:
        return select(ChatMessageModel).where(
            ChatMessageModel.agent_session_id == self.session_id,
            ChatMessageModel.type.in_(VISIBLE_TYPES),
        )

    async def _read_context(self, db: AsyncSession) -> list[TResponseInputItem]:
        rows = await db.scalars(self._context().order_by(AgentMessageModel.position))
        items: list[TResponseInputItem] = []
        for row in rows:
            data = row.message_data
            if row.type == "compaction" and isinstance(data, list):
                items.extend(data)
            else:
                items.append(cast(TResponseInputItem, data))
        return items

    async def get_context(self) -> list[TResponseInputItem]:
        async with self._db() as db:
            return await self._read_context(db)

    async def get_messages(
        self,
        paginator: BasePaginator | None = None,
        *,
        db: AsyncSession | None = None,
    ) -> list[ChatMessageModel]:
        stmt = self._history().order_by(
            ChatMessageModel.created_at.desc(), ChatMessageModel.position.desc()
        )
        paginator = paginator if paginator is not None else LimitOffsetPaginator()
        session_context = nullcontext(db) if db is not None else self._db()
        async with session_context as session:
            return list(await session.scalars(paginator.apply(stmt, ChatMessageModel)))

    async def start_turn(
        self,
        text: str,
        *,
        model: str,
        instructions: str | None = None,
        tools: Sequence[ToolParam] = (),
    ) -> SavedUserMessage:
        """Prepare the context and persist the new request against the same revision."""
        incoming: TResponseInputItem = {"role": "user", "content": text}

        while True:
            async with self._db.begin() as db:
                session = await self._lock_chat(db)
                if session is None:
                    raise NotFoundError("Chat not found")
                revision = session.revision
                context = await self._read_context(db)

            compacted = await self._compact_if_needed(
                context, incoming, model=model, instructions=instructions, tools=tools
            )

            async with self._db.begin() as db:
                session = await self._lock_chat(db)
                if session is None:
                    raise NotFoundError("Chat not found")
                if session.revision != revision:
                    continue

                if compacted is not None:
                    await db.execute(self._delete_context())
                    db.add(
                        AgentMessageModel(
                            agent_session_id=self.session_id,
                            type="compaction",
                            message_data=compacted,
                        )
                    )
                    # Allocate the snapshot's position before appending the input.
                    await db.flush()
                    context = compacted

                (row,) = await self._append_items(db, [incoming])
                session.revision += 1
                return SavedUserMessage(row.position, session.revision, [*context, incoming])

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
        db: AsyncSession,
        items: list[TResponseInputItem],
        *,
        expected_revision: int,
    ) -> None:
        """Write a complete agent turn in the caller's transaction."""
        session = await self._lock_chat(db)
        if session is None or session.revision != expected_revision:
            raise ChatChangedError("The chat changed while the agent was answering")
        await self._append_items(db, items)
        session.revision += 1

    async def _append_items(
        self, db: AsyncSession, items: list[TResponseInputItem]
    ) -> list[AgentMessageModel]:
        rows = [
            AgentMessageModel(
                agent_session_id=self.session_id, type=get_item_type(item), message_data=item
            )
            for item in items
        ]
        if any(row.type == "compaction" for row in rows):
            raise ValueError("Compaction items are managed by start_turn")
        db.add_all(rows)
        # SQLAlchemy fetches the database-generated position with INSERT RETURNING.
        await db.flush()
        db.add_all(
            ChatMessageModel(
                agent_session_id=self.session_id,
                position=row.position,
                type=row.type,
                message_data=row.message_data,
            )
            for row, item in zip(rows, items, strict=True)
            if row.type in VISIBLE_TYPES and item.get("phase") != "commentary"
        )
        return rows

    async def edit_message(
        self,
        position: int,
        new_msg: str,
        *,
        db: AsyncSession | None = None,
    ) -> SavedUserMessage:
        session_context = nullcontext(db) if db is not None else self._db.begin()
        async with session_context as db:
            session, message = await self._get_message_for_update(db, position)
            message.message_data = _edit_user_text(message.message_data, new_msg)
            await db.execute(
                delete(ChatMessageModel).where(
                    ChatMessageModel.agent_session_id == self.session_id,
                    ChatMessageModel.position > position,
                )
            )
            row = await db.scalar(
                self._context().where(AgentMessageModel.position == position)
            )
            if row is None:
                await self._restore_context(db)
            else:
                await db.execute(
                    self._delete_context().where(AgentMessageModel.position > position)
                )
                row.message_data = message.message_data
            session.revision += 1
            return SavedUserMessage(position, session.revision, await self._read_context(db))

    async def delete_message(self, position: int) -> None:
        async with self._db.begin() as db:
            session, message = await self._get_message_for_update(db, position)
            await db.delete(message)
            result = await db.execute(
                self._delete_context().where(AgentMessageModel.position == position)
            )
            if not result.rowcount:
                await self._restore_context(db)
            session.revision += 1

    async def _get_message_for_update(
        self, db: AsyncSession, position: int
    ) -> tuple[AgentSessionModel, ChatMessageModel]:
        session = await self._lock_chat(db)
        message = await db.scalar(
            self._history().where(ChatMessageModel.position == position)
        )
        if session is None or message is None:
            raise ChatMessageNotFoundError("Chat message not found")
        return session, message

    def _delete_context(self) -> Delete:
        return delete(AgentMessageModel).where(
            AgentMessageModel.agent_session_id == self.session_id
        )

    async def _restore_context(self, db: AsyncSession) -> None:
        """Rebuild replayable context when a compacted message is changed."""
        await db.flush()
        await db.execute(self._delete_context())
        history = self._history().with_only_columns(
            ChatMessageModel.agent_session_id,
            ChatMessageModel.position,
            ChatMessageModel.type,
            ChatMessageModel.message_data,
            ChatMessageModel.created_at,
        )
        await db.execute(
            insert(AgentMessageModel).from_select(
                ["agent_session_id", "position", "type", "message_data", "created_at"],
                history,
            )
        )

    async def clear_session(self) -> None:
        async with self._db.begin() as db:
            session = await self._lock_chat(db)
            if session is not None:
                await db.execute(self._delete_context())
                await db.execute(
                    delete(ChatMessageModel).where(
                        ChatMessageModel.agent_session_id == self.session_id
                    )
                )
                session.revision += 1
