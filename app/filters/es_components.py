"""Typed search filters for the Elasticsearch component indices."""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

ComponentType = Literal["cpu", "gpu", "ram", "motherboard", "psu", "ssd"]
IntList = Annotated[list[int], Field(min_length=1)]
StringList = Annotated[list[str], Field(min_length=1)]


def _iso_date(value: str) -> str:
    try:
        datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Expected an ISO 8601 date") from error
    return value


IsoDate = Annotated[str, AfterValidator(_iso_date)]


class BaseSearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: int | None = None
    id__in: IntList | None = None
    manufacturer: str | None = None
    model: str | None = None
    created_at__gte: IsoDate | None = None
    created_at__lte: IsoDate | None = None
    updated_at__gte: IsoDate | None = None
    updated_at__lte: IsoDate | None = None


class CpuSearchFilters(BaseSearchFilters):
    socket: str | None = None
    socket__in: StringList | None = None
    supported_ram_types: str | None = None
    supported_ram_types__in: StringList | None = None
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


class GpuSearchFilters(BaseSearchFilters):
    model_gpu: str | None = None
    memory_size: int | None = None
    memory_size__gte: int | None = None
    memory_size__lte: int | None = None
    memory_type: str | None = None
    memory_type__in: StringList | None = None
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


class RamSearchFilters(BaseSearchFilters):
    type: str | None = None
    type__in: StringList | None = None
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
    colour__in: StringList | None = None
    lighting: bool | None = None


class MotherboardSearchFilters(BaseSearchFilters):
    socket: str | None = None
    socket__in: StringList | None = None
    form_factor: str | None = None
    form_factor__in: StringList | None = None
    ram_type: str | None = None
    ram_type__in: StringList | None = None
    chipset: str | None = None
    chipset__in: StringList | None = None
    ram_slots: int | None = None
    ram_slots__gte: int | None = None
    ram_slots__lte: int | None = None
    m2_count: int | None = None
    m2_count__gte: int | None = None
    m2_count__lte: int | None = None
    lighting: bool | None = None
    vrm_heatsink: bool | None = None
    wifi: bool | None = None


class PsuSearchFilters(BaseSearchFilters):
    form_factor: str | None = None
    form_factor__in: StringList | None = None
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


class SsdSearchFilters(BaseSearchFilters):
    form_factor: str | None = None
    form_factor__in: StringList | None = None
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
    memory_type__in: StringList | None = None
    nvme: bool | None = None
    radiator: bool | None = None


def compile_manual_filters(filters: BaseSearchFilters) -> list[dict[str, Any]]:
    """Convert validated and explicitly declared fields into filter clauses."""
    conditions: list[dict[str, Any]] = []
    for name, value in filters.model_dump(mode="json", exclude_none=True).items():
        field, _, operator = name.partition("__")
        if field in {"manufacturer", "model"}:
            field += ".keyword"
        if operator in {"gte", "lte"}:
            conditions.append({"range": {field: {operator: value}}})
        elif operator == "in":
            conditions.append({"terms": {field: value}})
        elif not operator:
            conditions.append({"term": {field: value}})
        else:
            raise ValueError(f"Unsupported search filter: {name!r}")
    return conditions
