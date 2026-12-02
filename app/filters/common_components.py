"""Fields shared by SQLAlchemy and Elasticsearch component filters."""

from pydantic import BaseModel


class CommonComponentFilters(BaseModel):
    id__in: list[int] | None = None
    id: int | None = None
    manufacturer: str | None = None
    model: str | None = None


class CpuCommonFilters(CommonComponentFilters):
    socket__in: list[str] | None = None
    socket: str | None = None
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


class GpuCommonFilters(CommonComponentFilters):
    memory_type__in: list[str] | None = None
    model_gpu: str | None = None
    memory_size: int | None = None
    memory_size__gte: int | None = None
    memory_size__lte: int | None = None
    memory_type: str | None = None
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


class RamCommonFilters(CommonComponentFilters):
    type__in: list[str] | None = None
    colour__in: list[str] | None = None
    type: str | None = None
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
    lighting: bool | None = None


class MotherboardCommonFilters(CommonComponentFilters):
    socket__in: list[str] | None = None
    form_factor__in: list[str] | None = None
    ram_type__in: list[str] | None = None
    chipset__in: list[str] | None = None
    socket: str | None = None
    form_factor: str | None = None
    ram_type: str | None = None
    chipset: str | None = None
    ram_slots: int | None = None
    ram_slots__gte: int | None = None
    ram_slots__lte: int | None = None
    m2_count: int | None = None
    m2_count__gte: int | None = None
    m2_count__lte: int | None = None
    lighting: bool | None = None
    vrm_heatsink: bool | None = None
    wifi: bool | None = None


class PsuCommonFilters(CommonComponentFilters):
    form_factor__in: list[str] | None = None
    form_factor: str | None = None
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
    dimensions: str | None = None


class SsdCommonFilters(CommonComponentFilters):
    form_factor__in: list[str] | None = None
    memory_type__in: list[str] | None = None
    form_factor: str | None = None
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
    nvme: bool | None = None
    radiator: bool | None = None


class CaseCommonFilters(CommonComponentFilters):
    case_type: str | None = None
    motherboard_form_factor: str | None = None
    psu_form_factor: str | None = None
    reverse_layout_motherboard_support: bool | None = None
    gpu_max_length_mm__gte: float | None = None
    gpu_max_height_mm__gte: float | None = None
    cpu_cooler_max_height_mm__gte: float | None = None
    psu_max_length_mm__gte: float | None = None
    fans_total_count__gte: int | None = None


class CpuCoolerCommonFilters(CommonComponentFilters):
    cooler_type: str | None = None
    max_tdp_w__gte: float | None = None
    height_mm__lte: float | None = None
    ram_clearance_mm__gte: float | None = None
    radiator_size_mm: int | None = None
    fan_connector: str | None = None
    pump_connector: str | None = None
    noise_level_db__lte: float | None = None
    lighting: bool | None = None


class CaseFanCommonFilters(CommonComponentFilters):
    fan_size_mm: float | None = None
    fan_thickness_mm__lte: float | None = None
    fan_connector: str | None = None
    max_air_flow_cfm__gte: float | None = None
    static_pressure_mm_h2o__gte: float | None = None
    noise_level_db__lte: float | None = None
    reversible: bool | None = None
    lighting: bool | None = None
