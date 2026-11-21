from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, BaseModel


class UserModel(BaseModel):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    first_name: Mapped[str | None]
    last_name: Mapped[str | None]
    password: Mapped[str]
    active: Mapped[bool] = mapped_column(default=False)
    email_verified: Mapped[bool] = mapped_column(
        default=False, server_default=text("false")
    )
    is_admin: Mapped[bool] = mapped_column(default=False)


class UserCodeModel(Base):
    __abstract__ = True

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    code_hash: Mapped[str]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class EmailVerificationCodeModel(UserCodeModel):
    __tablename__ = "email_verification_codes"


class PasswordResetCodeModel(UserCodeModel):
    __tablename__ = "password_reset_codes"
