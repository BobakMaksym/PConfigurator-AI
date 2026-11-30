from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import BaseModel
from app.models.components import (
    CpuModel,
    GpuModel,
    MotherboardModel,
    PsuModel,
    RamModel,
    SsdModel,
)

CASCADE = "CASCADE"
SET_NULL = "SET NULL"


class BuildModel(BaseModel):
    __tablename__ = "builds"

    name: Mapped[str] = mapped_column(String(120), server_default="Нова конфігурація")
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete=CASCADE),
        index=True,
    )
    cpu_id: Mapped[int | None] = mapped_column(
        "cpu",
        ForeignKey("CPUs.id", ondelete=SET_NULL),
        index=True,
    )
    gpu_id: Mapped[int | None] = mapped_column(
        "gpu",
        ForeignKey("GPUs.id", ondelete=SET_NULL),
        index=True,
    )
    ram_id: Mapped[int | None] = mapped_column(
        "ram",
        ForeignKey("RAMs.id", ondelete=SET_NULL),
        index=True,
    )
    motherboard_id: Mapped[int | None] = mapped_column(
        "motherboard",
        ForeignKey("Motherboards.id", ondelete=SET_NULL),
        index=True,
    )
    psu_id: Mapped[int | None] = mapped_column(
        "psu",
        ForeignKey("PSUs.id", ondelete=SET_NULL),
        index=True,
    )
    ssd_id: Mapped[int | None] = mapped_column(
        "ssd",
        ForeignKey("SSDs.id", ondelete=SET_NULL),
        index=True,
    )

    cpu: Mapped[CpuModel | None] = relationship()
    gpu: Mapped[GpuModel | None] = relationship()
    ram: Mapped[RamModel | None] = relationship()
    motherboard: Mapped[MotherboardModel | None] = relationship()
    psu: Mapped[PsuModel | None] = relationship()
    ssd: Mapped[SsdModel | None] = relationship()
