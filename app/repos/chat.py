from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import cast

from agents import TResponseInputItem
from sqlalchemy import Delete, Select, delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.exception import NotFoundError
from app.models.chat import AgentMessageModel, AgentSessionModel, ChatMessageModel
from app.models.configuration import BuildModel
from app.pagination import BasePaginator, LimitOffsetPaginator

VISIBLE_TYPES = ("user_message", "assistant_message")


@dataclass(frozen=True)
class ChatMessageRecord:
    position: int
    type: str
    message_data: dict
    created_at: datetime


def get_item_type(item: TResponseInputItem) -> str:
    item_type = item.get("type", "message")
    return f"{item['role']}_message" if item_type == "message" else item_type


class ChatRepository:
    """Store chat state in the caller's transaction."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(self, *, configuration_id: int) -> None:
        await self._db.execute(insert(AgentSessionModel).values(configuration_id=configuration_id))

    async def get_session_id(self, configuration_id: int) -> int:
        session_id = await self._db.scalar(
            select(AgentSessionModel.id).where(
                AgentSessionModel.configuration_id == configuration_id
            )
        )
        if session_id is None:
            raise NotFoundError("Chat not found")
        return session_id

    async def find_owned_session_id(
        self, *, configuration_id: int, user_id: int
    ) -> int | None:
        stmt = (
            select(AgentSessionModel.id)
            .select_from(BuildModel)
            .outerjoin(
                AgentSessionModel, AgentSessionModel.configuration_id == BuildModel.id
            )
            .where(BuildModel.id == configuration_id, BuildModel.user_id == user_id)
        )
        result = await self._db.execute(stmt)
        row = result.one_or_none()
        if row is None:
            raise NotFoundError(f"Configuration id={configuration_id} not found")
        return row[0]

    async def lock_revision(self, session_id: int) -> int | None:
        return await self._db.scalar(
            select(AgentSessionModel.revision)
            .where(AgentSessionModel.id == session_id)
            .with_for_update()
        )

    def _context(self, session_id: int) -> Select[tuple[AgentMessageModel]]:
        return select(AgentMessageModel).where(
            AgentMessageModel.agent_session_id == session_id
        )

    def _history(self, session_id: int) -> Select[tuple[ChatMessageModel]]:
        return select(ChatMessageModel).where(
            ChatMessageModel.agent_session_id == session_id,
            ChatMessageModel.type.in_(VISIBLE_TYPES),
        )

    async def read_context(self, session_id: int) -> list[TResponseInputItem]:
        rows = await self._db.scalars(self._context(session_id).order_by(AgentMessageModel.position))
        items: list[TResponseInputItem] = []
        for row in rows:
            data = row.message_data
            if row.type == "compaction" and isinstance(data, list):
                items.extend(data)
            else:
                items.append(cast(TResponseInputItem, data))
        return items

    async def get_messages(
        self, session_id: int, paginator: BasePaginator | None = None
    ) -> list[ChatMessageRecord]:
        stmt = self._history(session_id).order_by(
            ChatMessageModel.created_at.desc(), ChatMessageModel.position.desc()
        )
        paginator = paginator if paginator is not None else LimitOffsetPaginator()
        rows = await self._db.scalars(paginator.apply(stmt, ChatMessageModel))
        return [
            ChatMessageRecord(row.position, row.type, row.message_data, row.created_at)
            for row in rows
        ]

    async def advance_revision(self, session_id: int) -> int:
        revision = await self._db.scalar(
            update(AgentSessionModel)
            .where(AgentSessionModel.id == session_id)
            .values(revision=AgentSessionModel.revision + 1)
            .returning(AgentSessionModel.revision)
        )
        assert revision is not None
        return revision

    async def replace_context(self, session_id: int, items: list[TResponseInputItem]) -> None:
        await self._db.execute(self._delete_context(session_id))
        self._db.add(
            AgentMessageModel(
                agent_session_id=session_id, type="compaction", message_data=items
            )
        )
        # Allocate the compacted row's position before appending the next input.
        await self._db.flush()

    async def append_items(
        self, session_id: int, items: list[TResponseInputItem]
    ) -> list[int]:
        rows = [
            AgentMessageModel(
                agent_session_id=session_id, type=get_item_type(item), message_data=item
            )
            for item in items
        ]
        if any(row.type == "compaction" for row in rows):
            raise ValueError("Compaction items are managed by start_turn")
        self._db.add_all(rows)
        # SQLAlchemy fetches the database-generated position with INSERT RETURNING.
        await self._db.flush()
        self._db.add_all(
            ChatMessageModel(
                agent_session_id=session_id,
                position=row.position,
                type=row.type,
                message_data=row.message_data,
            )
            for row, item in zip(rows, items, strict=True)
            if row.type in VISIBLE_TYPES and item.get("phase") != "commentary"
        )
        return [row.position for row in rows]

    async def get_visible_item(self, session_id: int, position: int) -> dict | None:
        stmt = self._history(session_id).with_only_columns(ChatMessageModel.message_data)
        return await self._db.scalar(stmt.where(ChatMessageModel.position == position))

    async def edit_and_truncate(self, session_id: int, position: int, item: dict) -> None:
        await self._db.execute(
            update(ChatMessageModel)
            .where(
                ChatMessageModel.agent_session_id == session_id,
                ChatMessageModel.position == position,
            )
            .values(message_data=item)
        )
        await self._db.execute(
            delete(ChatMessageModel).where(
                ChatMessageModel.agent_session_id == session_id,
                ChatMessageModel.position > position,
            )
        )
        edited_position = await self._db.scalar(
            update(AgentMessageModel)
            .where(
                AgentMessageModel.agent_session_id == session_id,
                AgentMessageModel.position == position,
            )
            .values(message_data=item)
            .returning(AgentMessageModel.position)
        )
        if edited_position is None:
            await self._restore_context(session_id)
        else:
            await self._db.execute(
                self._delete_context(session_id).where(AgentMessageModel.position > position)
            )

    async def delete_message(self, session_id: int, position: int) -> bool:
        deleted = await self._db.scalar(
            delete(ChatMessageModel)
            .where(
                ChatMessageModel.agent_session_id == session_id,
                ChatMessageModel.position == position,
                ChatMessageModel.type.in_(VISIBLE_TYPES),
            )
            .returning(ChatMessageModel.position)
        )
        if deleted is None:
            return False
        deleted_context = await self._db.scalar(
            self._delete_context(session_id)
            .where(AgentMessageModel.position == position)
            .returning(AgentMessageModel.position)
        )
        if deleted_context is None:
            await self._restore_context(session_id)
        return True

    def _delete_context(self, session_id: int) -> Delete:
        return delete(AgentMessageModel).where(
            AgentMessageModel.agent_session_id == session_id
        )

    async def _restore_context(self, session_id: int) -> None:
        """Rebuild replayable context when a compacted message is changed."""
        await self._db.flush()
        await self._db.execute(self._delete_context(session_id))
        history = self._history(session_id).with_only_columns(
            ChatMessageModel.agent_session_id,
            ChatMessageModel.position,
            ChatMessageModel.type,
            ChatMessageModel.message_data,
            ChatMessageModel.created_at,
        )
        await self._db.execute(
            insert(AgentMessageModel).from_select(
                ["agent_session_id", "position", "type", "message_data", "created_at"],
                history,
            )
        )

    async def clear_messages(self, session_id: int) -> None:
        await self._db.execute(self._delete_context(session_id))
        await self._db.execute(
            delete(ChatMessageModel).where(ChatMessageModel.agent_session_id == session_id)
        )


type ChatTransaction = Callable[[], AbstractAsyncContextManager[ChatRepository]]


def chat_transactions(session_factory: async_sessionmaker[AsyncSession]) -> ChatTransaction:
    @asynccontextmanager
    async def transaction() -> AsyncIterator[ChatRepository]:
        async with session_factory.begin() as db:
            yield ChatRepository(db)

    return transaction
