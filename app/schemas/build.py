from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ComponentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    manufacturer: str
    model: str
    extra_data: dict[str, str | int | bool]
    created_at: datetime
    updated_at: datetime


class CpuRead(ComponentRead):
    socket: str
    supported_ram_types: list[str]
    cores: int
    threads: int
    tdp_base: int
    tdp_max: int | None
    igp: bool | None


class GpuRead(ComponentRead):
    model_gpu: str
    memory_size: int
    memory_type: str
    monitors: int | None
    power_consumption: int
    additional_power: str | None
    fans: int | None
    lighting: bool | None


class RamRead(ComponentRead):
    type: str
    modules: int
    capacity: int
    speed: int
    cooling: bool | None
    colour: str | None
    lighting: bool | None


class MotherboardRead(ComponentRead):
    socket: str
    form_factor: str
    ram_type: str
    chipset: str
    ram_slots: int
    m2_count: int | None
    lighting: bool | None
    vrm_heatsink: bool | None
    wifi: bool | None


class PsuRead(ComponentRead):
    form_factor: str
    power: int
    mb_and_cpu_powersupply: str
    pci_e_8pin_6_2: int | None
    pci_e_16pin: int | None
    pci_e_6pin: int | None
    pci_e_8pin: int | None
    plus_12v: int | None
    dimensions: str | None
    efficiency: int | None
    cable_system: str | None
    certification: str | None


class SsdRead(ComponentRead):
    form_factor: str
    volume: int | None
    read_speed: int | None
    write_speed: int | None
    controller: str | None
    interface_m2: str | None
    memory_type: str | None
    nvme: bool | None
    radiator: bool | None


class BuildCreate(BaseModel):
    user_id: int = Field(gt=0)


class BuildUpdate(BaseModel):
    cpu: int | None = Field(default=None, gt=0)
    gpu: int | None = Field(default=None, gt=0)
    ram: int | None = Field(default=None, gt=0)
    motherboard: int | None = Field(default=None, gt=0)
    psu: int | None = Field(default=None, gt=0)
    ssd: int | None = Field(default=None, gt=0)


class BuildError(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule_code: str
    message: str


class BuildRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # user_id: int
    # created_at: datetime
    # updated_at: datetime
    # cpu_id: int | None
    # gpu_id: int | None
    # ram_id: int | None
    # motherboard_id: int | None
    # psu_id: int | None
    # ssd_id: int | None
    cpu: CpuRead | None
    gpu: GpuRead | None
    ram: RamRead | None
    motherboard: MotherboardRead | None
    psu: PsuRead | None
    ssd: SsdRead | None
    errors: list[BuildError] = Field(default_factory=list)


__all__ = [
    "BuildCreate",
    "BuildUpdate",
    "BuildRead",
    "BuildError",
    "CpuRead",
    "GpuRead",
    "RamRead",
    "MotherboardRead",
    "PsuRead",
    "SsdRead",
]
