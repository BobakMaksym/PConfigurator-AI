"""Validate manual filters against the indexed component fields."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import Boolean, DateTime, Integer, String

from app.models.components import (
    CpuModel, GpuModel, MotherboardModel, PsuModel, RamModel, SsdModel,
)

ComponentType = Literal["cpu", "gpu", "ram", "motherboard", "psu", "ssd"]
MODELS = {
    "cpu": CpuModel,
    "gpu": GpuModel,
    "ram": RamModel,
    "motherboard": MotherboardModel,
    "psu": PsuModel,
    "ssd": SsdModel,
}


class FilterCondition(BaseModel):
    field: str
    op: Literal["eq", "in", "gte", "lte"] = "eq"
    value: Any


def _field_type(component_type: ComponentType, field: str) -> tuple[str, str]:
    if field.startswith("extra_data."):
        key = field.removeprefix("extra_data.")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key):
            raise ValueError("Invalid extra_data key")
        return field, "extra"
    column = MODELS[component_type].__table__.columns.get(field)
    if column is None or field == "extra_data":
        raise ValueError(f"Unknown filter field for {component_type}: {field}")
    if field in {"manufacturer", "model"}:
        return f"{field}.keyword", "string"
    if isinstance(column.type, Boolean):
        return field, "boolean"
    if isinstance(column.type, Integer):
        return field, "number"
    if isinstance(column.type, DateTime):
        return field, "date"
    if isinstance(column.type, String):
        return field, "string"
    if field == "supported_ram_types" and component_type == "cpu":
        return field, "string"
    raise ValueError(f"Unsupported filter field: {field}")


def _cast(value: Any, kind: str) -> Any:
    if kind == "boolean":
        if type(value) is not bool:
            raise ValueError("Expected a boolean filter value")
        return value
    if kind == "number":
        if type(value) is not int:
            raise ValueError("Expected an integer filter value")
        return value
    if kind == "date":
        if not isinstance(value, str):
            raise ValueError("Expected an ISO 8601 date")
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("Expected an ISO 8601 date") from error
        return value
    if kind == "extra":
        if type(value) is bool:
            return str(value).lower()
        if type(value) in (str, int):
            return str(value)
        raise ValueError("Expected a scalar extra_data value")
    if not isinstance(value, str):
        raise ValueError("Expected a string filter value")
    return value


def compile_manual_filters(
    component_type: ComponentType, filters: list[FilterCondition]
) -> list[dict[str, Any]]:
    result = []
    for condition in filters:
        field, kind = _field_type(component_type, condition.field)
        if condition.op in ("gte", "lte"):
            if kind not in ("number", "date"):
                raise ValueError(f"Range filter is not supported for {condition.field}")
            result.append({"range": {field: {condition.op: _cast(condition.value, kind)}}})
        elif condition.op == "in":
            if not isinstance(condition.value, list):
                raise ValueError("'in' requires a list")
            result.append({"terms": {field: [_cast(v, kind) for v in condition.value]}})
        else:
            result.append({"term": {field: _cast(condition.value, kind)}})
    return result


__all__ = ["ComponentType", "FilterCondition", "compile_manual_filters"]
