from sqlalchemy import text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models import BaseModel


class BaseComponentModel(BaseModel):
    __abstract__ = True

    manufacturer: Mapped[str] = mapped_column(index=True)
    model: Mapped[str] = mapped_column(index=True)
    extra_data: Mapped[dict[str, str | int | bool]] = mapped_column(
        JSONB,
        server_default=text("'{}'::jsonb"),
    )


class CpuModel(BaseComponentModel):
    __tablename__ = "CPUs"
    socket: Mapped[str]
    supported_ram_types: Mapped[list[str]] = mapped_column(JSONB)
    cores: Mapped[int]
    threads: Mapped[int]
    tdp_base: Mapped[int]
    tdp_max: Mapped[int | None]
    igp: Mapped[bool | None]


class GpuModel(BaseComponentModel):
    __tablename__ = "GPUs"
    model_gpu: Mapped[str]
    memory_size: Mapped[int]
    memory_type: Mapped[str]
    monitors: Mapped[int | None]
    power_consumption: Mapped[int]
    additional_power: Mapped[str | None]
    fans: Mapped[int | None]
    lighting: Mapped[bool | None]


class RamModel(BaseComponentModel):
    __tablename__ = "RAMs"
    type: Mapped[str]
    modules: Mapped[int]
    capacity: Mapped[int]
    speed: Mapped[int]
    cooling: Mapped[bool | None]
    colour: Mapped[str | None]
    lighting: Mapped[bool | None]


class MotherboardModel(BaseComponentModel):
    __tablename__ = "Motherboards"
    socket: Mapped[str]
    form_factor: Mapped[str]
    ram_type: Mapped[str]
    chipset: Mapped[str]
    ram_slots: Mapped[int]
    m2_count: Mapped[int | None]
    lighting: Mapped[bool | None]
    vrm_heatsink: Mapped[bool | None]
    wifi: Mapped[bool | None]


class PsuModel(BaseComponentModel):
    __tablename__ = "PSUs"
    form_factor: Mapped[str]
    power: Mapped[int]
    mb_and_cpu_powersupply: Mapped[str]
    efficiency: Mapped[int | None]
    plus_12v: Mapped[int | None]
    pci_e_8pin_6_2: Mapped[int | None]
    pci_e_16pin: Mapped[int | None]
    pci_e_6pin: Mapped[int | None]
    pci_e_8pin: Mapped[int | None]
    cable_system: Mapped[str | None]
    certification: Mapped[str | None]
    cooling_system: Mapped[str | None]
    fan_bearing: Mapped[str | None]
    manufacturers_warranty: Mapped[int | None]
    dimensions: Mapped[str | None]
    over_voltage_protection_ovp: Mapped[bool | None]
    over_power_protection_opp: Mapped[bool | None]
    short_circuit_protection: Mapped[bool | None]


class SsdModel(BaseComponentModel):
    __tablename__ = "SSDs"
    form_factor: Mapped[str]
    volume: Mapped[int | None]
    read_speed: Mapped[int | None]
    write_speed: Mapped[int | None]
    controller: Mapped[str | None]
    interface_m2: Mapped[str | None]
    memory_type: Mapped[str | None]
    nvme: Mapped[bool | None]
    radiator: Mapped[bool | None]
