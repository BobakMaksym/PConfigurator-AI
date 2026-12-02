from typing import TypedDict

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models import BaseModel


class BaseComponentModel(BaseModel):
    __abstract__ = True

    manufacturer: Mapped[str] = mapped_column(index=True, sort_order=-99)
    model: Mapped[str] = mapped_column(index=True, sort_order=-98)
    extra_data: Mapped[dict[str, str | int | bool]] = mapped_column(
        JSONB,
        server_default=text("'{}'::jsonb"),
        sort_order=100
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
    pci_e_8pin_6_2: Mapped[int | None]
    pci_e_16pin: Mapped[int | None]
    pci_e_6pin: Mapped[int | None]
    pci_e_8pin: Mapped[int | None]
    plus_12v: Mapped[int | None]
    dimensions: Mapped[str | None]
    efficiency: Mapped[int | None]
    cable_system: Mapped[str | None]
    certification: Mapped[str | None]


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


class CpuCoolerModel(BaseComponentModel):
    __tablename__ = "CpuCoolers"

    cooler_type: Mapped[str | None]
    supported_sockets: Mapped[list[str] | None] = mapped_column(JSONB(none_as_null=True))
    max_tdp_w: Mapped[float | None]
    height_mm: Mapped[float | None]
    ram_clearance_mm: Mapped[float | None]
    radiator_size_mm: Mapped[int | None]
    dimensions_mm: Mapped[list[float] | None] = mapped_column(JSONB(none_as_null=True))
    fan_size_mm: Mapped[float | None]
    fan_thickness_mm: Mapped[float | None]
    fan_count: Mapped[int | None]
    fan_connector: Mapped[str | None]
    pump_connector: Mapped[str | None]
    lighting_connector: Mapped[str | None]
    max_rpm: Mapped[int | None]
    noise_level_db: Mapped[float | None]
    lighting: Mapped[bool | None]


class CaseFanModel(BaseComponentModel):
    __tablename__ = "CaseFans"

    fan_size_mm: Mapped[float | None]
    fan_thickness_mm: Mapped[float | None]
    fan_count: Mapped[int | None]
    fan_connector: Mapped[str | None]
    lighting_connector: Mapped[str | None]
    speed_controller: Mapped[str | None]
    min_rpm: Mapped[int | None]
    max_rpm: Mapped[int | None]
    max_air_flow_cfm: Mapped[float | None]
    static_pressure_mm_h2o: Mapped[float | None]
    noise_level_db: Mapped[float | None]
    reversible: Mapped[bool | None]
    lighting: Mapped[bool | None]


class FanMount(TypedDict):
    count: int
    diameter_mm: float


class CaseModel(BaseComponentModel):
    __tablename__ = "Cases"

    case_type: Mapped[str | None]
    # The catalogue reports one board form factor per case.
    motherboard_form_factor: Mapped[str | None]
    reverse_layout_motherboard_support: Mapped[bool | None]
    psu_form_factor: Mapped[str | None]
    psu_max_length_mm: Mapped[float | None]
    gpu_max_length_mm: Mapped[float | None]
    gpu_max_height_mm: Mapped[float | None]
    cpu_cooler_max_height_mm: Mapped[float | None]
    expansion_slots_count: Mapped[int | None]
    bays_3_5_inch: Mapped[int | None]
    internal_bays_2_5_inch: Mapped[int | None]
    # Position keys are rear, front, side, top and bottom when reported.
    fan_mounts: Mapped[dict[str, FanMount] | None] = mapped_column(JSONB(none_as_null=True))
    radiator_mounts_mm: Mapped[dict[str, int] | None] = mapped_column(JSONB(none_as_null=True))
    fans_total_count: Mapped[int | None]
    usb_a_2_0_port_count: Mapped[int | None]
    usb_a_5gbps_port_count: Mapped[int | None]
    usb_c_5gbps_port_count: Mapped[int | None]
    usb_c_10gbps_port_count: Mapped[int | None]
    usb_c_20gbps_port_count: Mapped[int | None]
    dimensions_mm: Mapped[list[float] | None] = mapped_column(JSONB(none_as_null=True))
    front_panel_material: Mapped[str | None]
    side_panel_window: Mapped[str | None]
    dust_filter: Mapped[str | None]
