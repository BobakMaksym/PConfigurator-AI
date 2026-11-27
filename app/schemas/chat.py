from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel

from app.models.chat import ChatMessageModel


class ChatMessageRead(BaseModel):
    position: int
    role: Literal["user", "assistant"]
    text: str
    created_at: datetime

    @classmethod
    def from_message(cls, message: ChatMessageModel) -> Self:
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
