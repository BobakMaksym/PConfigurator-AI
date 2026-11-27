from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Identity, Index, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class AgentSessionModel(Base):
    __tablename__ = "agent_sessions"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    configuration_id: Mapped[int] = mapped_column(
        ForeignKey("builds.id", ondelete="CASCADE"),
        unique=True,
    )
    revision: Mapped[int] = mapped_column(server_default="0")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )


class AgentMessageModel(Base):
    __tablename__ = "agent_messages"
    __table_args__ = (
        Index(
            "ix_agent_messages_session_position", "agent_session_id", "position", unique=True
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    agent_session_id: Mapped[int] = mapped_column(
        ForeignKey("agent_sessions.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(BigInteger, Identity(always=False))
    type: Mapped[str]
    message_data: Mapped[dict | list] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ChatMessageModel(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index(
            "ix_chat_messages_session_position", "agent_session_id", "position", unique=True
        ),
        Index(
            "ix_chat_messages_session_created_position",
            "agent_session_id",
            "created_at",
            "position",
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    agent_session_id: Mapped[int] = mapped_column(
        ForeignKey("agent_sessions.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(BigInteger)
    type: Mapped[str]
    message_data: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
