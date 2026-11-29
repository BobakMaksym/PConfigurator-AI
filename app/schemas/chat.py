from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field

from app.repos.chat import ChatMessageRecord


class ChatMessageEdit(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    type: Literal["edit_message"]
    position: int = Field(strict=True, gt=0, le=2**63 - 1)
    text: str = Field(min_length=1)


class ChatMessageRead(BaseModel):
    position: int
    role: Literal["user", "assistant"]
    text: str
    created_at: datetime

    @classmethod
    def from_message(cls, message: ChatMessageRecord) -> Self:
        content = message.message_data.get("content")
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            text = "\n".join(
                (
                    part.get("refusal", "")
                    if part.get("type") == "refusal"
                    else part.get("text", "")
                )
                for part in content
                if isinstance(part, dict)
                and part.get("type") in {"input_text", "output_text", "refusal"}
            )
        else:
            text = ""

        return cls(
            position=message.position,
            role="user" if message.type == "user_message" else "assistant",
            text=text,
            created_at=message.created_at,
        )
