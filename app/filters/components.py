from datetime import datetime

from fastapi_filter.contrib.sqlalchemy import Filter

from app.models.components import (
    CpuModel,
    GpuModel,
    MotherboardModel,
    PsuModel,
    RamModel,
    SsdModel,
)


class BaseComponentFilter(Filter):
    id: int | None = None
    id__in: list[int] | None = None
    manufacturer: str | None = None
    manufacturer__ilike: str | None = None
    model: str | None = None
    model__ilike: str | None = None
    created_at__gte: datetime | None = None
    created_at__lte: datetime | None = None
    updated_at__gte: datetime | None = None
    updated_at__lte: datetime | None = None
    order_by: list[str] | None = None


class CpuFilter(BaseComponentFilter):
    socket: str | None = None
    socket__in: list[str] | None = None
    supported_ram_types: list[str] | None = None
    cores: int | None = None
    cores__gte: int | None = None
    cores__lte: int | None = None
    threads: int | None = None
    threads__gte: int | None = None
    threads__lte: int | None = None
    tdp_base: int | None = None
    tdp_base__gte: int | None = None
    tdp_base__lte: int | None = None
    tdp_max: int | None = None
    tdp_max__gte: int | None = None
    tdp_max__lte: int | None = None
    igp: bool | None = None

    class Constants(Filter.Constants):
        model = CpuModel


class GpuFilter(BaseComponentFilter):
    model_gpu: str | None = None
    model_gpu__ilike: str | None = None
    memory_size: int | None = None
    memory_size__gte: int | None = None
    memory_size__lte: int | None = None
    memory_type: str | None = None
    memory_type__in: list[str] | None = None
    monitors: int | None = None
    monitors__gte: int | None = None
    monitors__lte: int | None = None
    power_consumption: int | None = None
    power_consumption__gte: int | None = None
    power_consumption__lte: int | None = None
    additional_power: str | None = None
    fans: int | None = None
    fans__gte: int | None = None
    fans__lte: int | None = None
    lighting: bool | None = None

    class Constants(Filter.Constants):
        model = GpuModel


class RamFilter(BaseComponentFilter):
    type: str | None = None
    type__in: list[str] | None = None
    modules: int | None = None
    modules__gte: int | None = None
    modules__lte: int | None = None
    capacity: int | None = None
    capacity__gte: int | None = None
    capacity__lte: int | None = None
    speed: int | None = None
    speed__gte: int | None = None
    speed__lte: int | None = None
    cooling: bool | None = None
    colour: str | None = None
    colour__in: list[str] | None = None
    lighting: bool | None = None

    class Constants(Filter.Constants):
        model = RamModel


class MotherboardFilter(BaseComponentFilter):
    socket: str | None = None
    socket__in: list[str] | None = None
    form_factor: str | None = None
    form_factor__in: list[str] | None = None
    ram_type: str | None = None
    ram_type__in: list[str] | None = None
    chipset: str | None = None
    chipset__in: list[str] | None = None
    ram_slots: int | None = None
    ram_slots__gte: int | None = None
    ram_slots__lte: int | None = None
    m2_count: int | None = None
    m2_count__gte: int | None = None
    m2_count__lte: int | None = None
    lighting: bool | None = None
    vrm_heatsink: bool | None = None
    wifi: bool | None = None

    class Constants(Filter.Constants):
        model = MotherboardModel


class PsuFilter(BaseComponentFilter):
    form_factor: str | None = None
    form_factor__in: list[str] | None = None
    power: int | None = None
    power__gte: int | None = None
    power__lte: int | None = None
    mb_and_cpu_powersupply: str | None = None
    efficiency: int | None = None
    efficiency__gte: int | None = None
    efficiency__lte: int | None = None
    plus_12v: int | None = None
    plus_12v__gte: int | None = None
    plus_12v__lte: int | None = None
    pci_e_8pin_6_2: int | None = None
    pci_e_16pin: int | None = None
    pci_e_6pin: int | None = None
    pci_e_8pin: int | None = None
    cable_system: str | None = None
    certification: str | None = None
    cooling_system: str | None = None
    fan_bearing: str | None = None
    manufacturers_warranty: int | None = None
    manufacturers_warranty__gte: int | None = None
    manufacturers_warranty__lte: int | None = None
    dimensions: str | None = None
    over_voltage_protection_ovp: bool | None = None
    over_power_protection_opp: bool | None = None
    short_circuit_protection: bool | None = None

    class Constants(Filter.Constants):
        model = PsuModel


class SsdFilter(BaseComponentFilter):
    form_factor: str | None = None
    form_factor__in: list[str] | None = None
    volume: int | None = None
    volume__gte: int | None = None
    volume__lte: int | None = None
    read_speed: int | None = None
    read_speed__gte: int | None = None
    read_speed__lte: int | None = None
    write_speed: int | None = None
    write_speed__gte: int | None = None
    write_speed__lte: int | None = None
    controller: str | None = None
    interface_m2: str | None = None
    memory_type: str | None = None
    memory_type__in: list[str] | None = None
    nvme: bool | None = None
    radiator: bool | None = None

    class Constants(Filter.Constants):
        model = SsdModel
