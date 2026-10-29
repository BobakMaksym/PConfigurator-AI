from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models import BaseModel

CASCADE = "CASCADE"
SET_NULL = "SET NULL"


class BuildModel(BaseModel):
    __tablename__ = "builds"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete=CASCADE),
        index=True,
    )
    cpu: Mapped[int | None] = mapped_column(
        ForeignKey("CPUs.id", ondelete=SET_NULL),
        index=True,
    )
    gpu: Mapped[int | None] = mapped_column(
        ForeignKey("GPUs.id", ondelete=SET_NULL),
        index=True,
    )
    ram: Mapped[int | None] = mapped_column(
        ForeignKey("RAMs.id", ondelete=SET_NULL),
        index=True,
    )
    motherboard: Mapped[int | None] = mapped_column(
        ForeignKey("Motherboards.id", ondelete=SET_NULL),
        index=True,
    )
    psu: Mapped[int | None] = mapped_column(
        ForeignKey("PSUs.id", ondelete=SET_NULL),
        index=True,
    )
    ssd: Mapped[int | None] = mapped_column(
        ForeignKey("SSDs.id", ondelete=SET_NULL),
        index=True,
    )
