from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.components import FanMount


class ComponentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    manufacturer: str
    model: str
    extra_data: dict[str, str | int | bool]
    created_at: datetime
    updated_at: datetime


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
