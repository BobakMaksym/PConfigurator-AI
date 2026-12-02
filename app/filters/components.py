from datetime import datetime

from fastapi_filter.contrib.sqlalchemy import Filter
from pydantic import Field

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

from app.models.components import (
    CaseModel,
    CpuCoolerModel,
    CaseFanModel,
    CpuModel,
    GpuModel,
    MotherboardModel,
    PsuModel,
    RamModel,
    SsdModel,
)


class BaseComponentFilter(CommonComponentFilters, Filter):
    manufacturer__ilike: str | None = None
    model__ilike: str | None = None
    created_at__gte: datetime | None = None
    created_at__lte: datetime | None = None
    updated_at__gte: datetime | None = None
    updated_at__lte: datetime | None = None
    order_by: list[str] | None = None


class CpuFilter(CpuCommonFilters, BaseComponentFilter):
    supported_ram_types: list[str] | None = Field(None, alias="supported_ram_types__in")

    class Constants(Filter.Constants):
        model = CpuModel


class GpuFilter(GpuCommonFilters, BaseComponentFilter):
    model_gpu__ilike: str | None = None

    class Constants(Filter.Constants):
        model = GpuModel


class RamFilter(RamCommonFilters, BaseComponentFilter):
    class Constants(Filter.Constants):
        model = RamModel


class MotherboardFilter(MotherboardCommonFilters, BaseComponentFilter):
    class Constants(Filter.Constants):
        model = MotherboardModel


class PsuFilter(PsuCommonFilters, BaseComponentFilter):
    cooling_system: str | None = None
    fan_bearing: str | None = None
    manufacturers_warranty: int | None = None
    manufacturers_warranty__gte: int | None = None
    manufacturers_warranty__lte: int | None = None
    over_voltage_protection_ovp: bool | None = None
    over_power_protection_opp: bool | None = None
    short_circuit_protection: bool | None = None

    class Constants(Filter.Constants):
        model = PsuModel


class SsdFilter(SsdCommonFilters, BaseComponentFilter):
    class Constants(Filter.Constants):
        model = SsdModel


class CaseFilter(CaseCommonFilters, BaseComponentFilter):
    class Constants(Filter.Constants):
        model = CaseModel


class CpuCoolerFilter(CpuCoolerCommonFilters, BaseComponentFilter):
    class Constants(Filter.Constants):
        model = CpuCoolerModel


class CaseFanFilter(CaseFanCommonFilters, BaseComponentFilter):
    class Constants(Filter.Constants):
        model = CaseFanModel
