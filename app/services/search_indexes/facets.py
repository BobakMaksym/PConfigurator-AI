"""Facet fields and value types for each component index."""

from dataclasses import dataclass

from app.filters.es_components import ComponentType


@dataclass(frozen=True, slots=True)
class FacetField:
    value_type: type[str] | type[int] | type[float] | type[bool]
    index_field: str | None = None


FACET_FIELDS: dict[ComponentType, dict[str, FacetField]] = {
    "cpu": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "socket": FacetField(str),
        "supported_ram_types": FacetField(str),
        "cores": FacetField(int),
        "threads": FacetField(int),
        "tdp_base": FacetField(int),
        "tdp_max": FacetField(int),
        "igp": FacetField(bool),
    },
    "gpu": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "model_gpu": FacetField(str),
        "memory_size": FacetField(int),
        "memory_type": FacetField(str),
        "monitors": FacetField(int),
        "power_consumption": FacetField(int),
        "additional_power": FacetField(str),
        "fans": FacetField(int),
        "lighting": FacetField(bool),
    },
    "ram": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "type": FacetField(str),
        "modules": FacetField(int),
        "capacity": FacetField(int),
        "speed": FacetField(int),
        "cooling": FacetField(bool),
        "colour": FacetField(str),
        "lighting": FacetField(bool),
    },
    "motherboard": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "socket": FacetField(str),
        "form_factor": FacetField(str),
        "ram_type": FacetField(str),
        "chipset": FacetField(str),
        "ram_slots": FacetField(int),
        "m2_count": FacetField(int),
        "lighting": FacetField(bool),
        "vrm_heatsink": FacetField(bool),
        "wifi": FacetField(bool),
    },
    "psu": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "form_factor": FacetField(str),
        "power": FacetField(int),
        "mb_and_cpu_powersupply": FacetField(str),
        "pci_e_8pin_6_2": FacetField(int),
        "pci_e_16pin": FacetField(int),
        "pci_e_6pin": FacetField(int),
        "pci_e_8pin": FacetField(int),
        "plus_12v": FacetField(int),
        "dimensions": FacetField(str),
        "efficiency": FacetField(int),
        "cable_system": FacetField(str),
        "certification": FacetField(str),
    },
    "ssd": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "form_factor": FacetField(str),
        "volume": FacetField(int),
        "read_speed": FacetField(int),
        "write_speed": FacetField(int),
        "controller": FacetField(str),
        "interface_m2": FacetField(str),
        "memory_type": FacetField(str),
        "nvme": FacetField(bool),
        "radiator": FacetField(bool),
    },
    "case": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "case_type": FacetField(str),
        "motherboard_form_factor": FacetField(str),
        "psu_form_factor": FacetField(str),
        "reverse_layout_motherboard_support": FacetField(bool),
        "fans_total_count": FacetField(int),
    },
    "cpu_cooler": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "cooler_type": FacetField(str),
        "supported_sockets": FacetField(str),
        "radiator_size_mm": FacetField(int),
        "fan_connector": FacetField(str),
        "pump_connector": FacetField(str),
        "lighting": FacetField(bool),
    },
    "case_fan": {
        "manufacturer": FacetField(str, "manufacturer.keyword"),
        "fan_size_mm": FacetField(float),
        "fan_connector": FacetField(str),
        "reversible": FacetField(bool),
        "lighting": FacetField(bool),
    },
}
