from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.models.components import FanMount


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


class CaseRead(ComponentRead):
    case_type: str | None
    motherboard_form_factor: str | None
    reverse_layout_motherboard_support: bool | None
    psu_form_factor: str | None
    psu_max_length_mm: float | None
    gpu_max_length_mm: float | None
    gpu_max_height_mm: float | None
    cpu_cooler_max_height_mm: float | None
    expansion_slots_count: int | None
    bays_3_5_inch: int | None
    internal_bays_2_5_inch: int | None
    fan_mounts: dict[str, FanMount] | None
    radiator_mounts_mm: dict[str, int] | None
    fans_total_count: int | None
    usb_a_2_0_port_count: int | None
    usb_a_5gbps_port_count: int | None
    usb_c_5gbps_port_count: int | None
    usb_c_10gbps_port_count: int | None
    usb_c_20gbps_port_count: int | None
    dimensions_mm: list[float] | None
    front_panel_material: str | None
    side_panel_window: str | None
    dust_filter: str | None


class CpuCoolerRead(ComponentRead):
    cooler_type: str | None
    supported_sockets: list[str] | None
    max_tdp_w: float | None
    height_mm: float | None
    ram_clearance_mm: float | None
    radiator_size_mm: int | None
    dimensions_mm: list[float] | None
    fan_size_mm: float | None
    fan_thickness_mm: float | None
    fan_count: int | None
    fan_connector: str | None
    pump_connector: str | None
    lighting_connector: str | None
    max_rpm: int | None
    noise_level_db: float | None
    lighting: bool | None


class CaseFanRead(ComponentRead):
    fan_size_mm: float | None
    fan_thickness_mm: float | None
    fan_count: int | None
    fan_connector: str | None
    lighting_connector: str | None
    speed_controller: str | None
    min_rpm: int | None
    max_rpm: int | None
    max_air_flow_cfm: float | None
    static_pressure_mm_h2o: float | None
    noise_level_db: float | None
    reversible: bool | None
    lighting: bool | None


class BuildCreate(BaseModel):
    user_id: int = Field(gt=0)


class BuildUpdate(BaseModel):
    cpu: int | None = Field(default=None, gt=0)
    gpu: int | None = Field(default=None, gt=0)
    ram: int | None = Field(default=None, gt=0)
    motherboard: int | None = Field(default=None, gt=0)
    psu: int | None = Field(default=None, gt=0)
    ssd: int | None = Field(default=None, gt=0)


class ConfigurationRename(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ]


class ConfigurationNameRead(BaseModel):
    name: str


class ConfigurationUpdate(BaseModel):
    """Update components; use -1 to remove one."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "cpu_id": 1,
                    "gpu_id": 3,
                    "ram_id": 3,
                    "motherboard_id": -1,
                    "psu_id": -1,
                    "ssd_id": 7,
                    "case_id": 9,
                    "cpu_cooler_id": 2,
                    "case_fan_id": -1,
                }
            ]
        },
    )

    cpu_id: StrictInt = Field(None, description="ID >= 1; -1 removes CPU.")
    gpu_id: StrictInt = Field(None, description="ID >= 1; -1 removes GPU.")
    ram_id: StrictInt = Field(None, description="ID >= 1; -1 removes RAM.")
    motherboard_id: StrictInt = Field(
        None,
        description="ID >= 1; -1 removes motherboard.",
    )
    psu_id: StrictInt = Field(None, description="ID >= 1; -1 removes PSU.")
    ssd_id: StrictInt = Field(None, description="ID >= 1; -1 removes SSD.")
    case_id: StrictInt = Field(None, description="ID >= 1; -1 removes the case.")
    cpu_cooler_id: StrictInt = Field(
        None, description="ID >= 1; -1 removes the CPU cooler."
    )
    case_fan_id: StrictInt = Field(
        None, description="ID >= 1; -1 removes the case fan."
    )

    @model_validator(mode="before")
    @classmethod
    def reject_null(cls, data: object) -> object:
        # Omitted fields are valid for PATCH; an explicit null is not a removal command.
        if isinstance(data, dict) and any(value is None for value in data.values()):
            raise ValueError("Use -1 to remove a component; null is not allowed")
        return data

    @field_validator(
        "cpu_id",
        "gpu_id",
        "ram_id",
        "motherboard_id",
        "psu_id",
        "ssd_id",
        "case_id",
        "cpu_cooler_id",
        "case_fan_id",
    )
    @classmethod
    def validate_component_id(cls, value: int | None) -> int | None:
        # None is only the internal default for omitted PATCH fields.
        if value is not None and value != -1 and value < 1:
            raise ValueError("component id must be >= 1 or -1")
        return value


class BuildError(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule_code: str
    message: str


class BuildRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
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
    case: CaseRead | None
    cpu_cooler: CpuCoolerRead | None
    case_fan: CaseFanRead | None
    errors: list[BuildError] = Field(default_factory=list)


__all__ = [
    "BuildCreate",
    "BuildUpdate",
    "ConfigurationUpdate",
    "BuildRead",
    "BuildError",
    "CpuRead",
    "GpuRead",
    "RamRead",
    "MotherboardRead",
    "PsuRead",
    "SsdRead",
]
