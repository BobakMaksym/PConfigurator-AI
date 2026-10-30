"""Convert loaded SQLAlchemy component models to rule-engine snapshots."""

from __future__ import annotations

from app.models.components import (
    CpuModel,
    GpuModel,
    MotherboardModel,
    PsuModel,
    RamModel,
    SsdModel,
)
from app.rules_engine.domain import (
    Configuration,
    Cpu,
    Gpu,
    Motherboard,
    Psu,
    Ram,
    Ssd,
)


def configuration_from_models(
    *,
    cpu: CpuModel | None = None,
    gpu: GpuModel | None = None,
    ram: RamModel | None = None,
    motherboard: MotherboardModel | None = None,
    psu: PsuModel | None = None,
    ssd: SsdModel | None = None,
    configuration_id: int | None = None,
) -> Configuration:
    """Build a snapshot from models already fetched by the caller."""
    return Configuration(
        cpu=Cpu(
            socket=cpu.socket,
            supported_ram_types=tuple(cpu.supported_ram_types),
            tdp_base=cpu.tdp_base,
            tdp_max=cpu.tdp_max,
            id=cpu.id,
        ) if cpu is not None else None,
        gpu=Gpu(power_consumption=gpu.power_consumption, id=gpu.id)
        if gpu is not None else None,
        ram=Ram(type=ram.type, modules=ram.modules, id=ram.id)
        if ram is not None else None,
        motherboard=Motherboard(
            socket=motherboard.socket,
            ram_type=motherboard.ram_type,
            ram_slots=motherboard.ram_slots,
            id=motherboard.id,
        ) if motherboard is not None else None,
        psu=Psu(power=psu.power, id=psu.id) if psu is not None else None,
        ssd=Ssd(form_factor=ssd.form_factor, id=ssd.id)
        if ssd is not None else None,
        id=configuration_id,
    )


__all__ = ["configuration_from_models"]
