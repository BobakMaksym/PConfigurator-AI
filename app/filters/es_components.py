"""Typed search filters for the Elasticsearch component indices."""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, ConfigDict

from app.filters.common_components import (
    CaseCommonFilters,
    CpuCoolerCommonFilters,
    CaseFanCommonFilters,
    CommonComponentFilters,
    CpuCommonFilters,
    GpuCommonFilters,
    MotherboardCommonFilters,
    PsuCommonFilters,
    RamCommonFilters,
    SsdCommonFilters,
)

ComponentType = Literal["cpu", "gpu", "ram", "motherboard", "psu", "ssd", "case", "cpu_cooler", "case_fan"]


def _iso_date(value: str) -> str:
    try:
        datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Expected an ISO 8601 date") from error
    return value


IsoDate = Annotated[str, AfterValidator(_iso_date)]


class BaseSearchFilters(CommonComponentFilters):
    model_config = ConfigDict(extra="forbid", strict=True)

    created_at__gte: IsoDate | None = None
    created_at__lte: IsoDate | None = None
    updated_at__gte: IsoDate | None = None
    updated_at__lte: IsoDate | None = None


class CpuSearchFilters(CpuCommonFilters, BaseSearchFilters):
    supported_ram_types__in: list[str] | None = None


class GpuSearchFilters(GpuCommonFilters, BaseSearchFilters):
    pass


class RamSearchFilters(RamCommonFilters, BaseSearchFilters):
    pass


class MotherboardSearchFilters(MotherboardCommonFilters, BaseSearchFilters):
    pass


class PsuSearchFilters(PsuCommonFilters, BaseSearchFilters):
    pass


class SsdSearchFilters(SsdCommonFilters, BaseSearchFilters):
    pass


class CaseSearchFilters(CaseCommonFilters, BaseSearchFilters):
    pass


class CpuCoolerSearchFilters(CpuCoolerCommonFilters, BaseSearchFilters):
    supported_sockets__in: list[str] | None = None


class CaseFanSearchFilters(CaseFanCommonFilters, BaseSearchFilters):
    pass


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
