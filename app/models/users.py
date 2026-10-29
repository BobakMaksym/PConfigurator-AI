from sqlalchemy.orm import Mapped, mapped_column

from app.models import BaseModel


class UserModel(BaseModel):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(unique=True)
