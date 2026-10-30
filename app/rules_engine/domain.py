"""Component data used when evaluating a PC configuration.

These are snapshots of the characteristics needed by compatibility rules.
Database models remain responsible for persistence.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Cpu:
    socket: str
    supported_ram_types: tuple[str, ...]
    tdp_base: int
    tdp_max: int | None = None
    id: int | None = None


@dataclass(frozen=True, slots=True)
class Gpu:
    power_consumption: int
    id: int | None = None


@dataclass(frozen=True, slots=True)
class Ram:
    type: str
    modules: int
    id: int | None = None


@dataclass(frozen=True, slots=True)
class Motherboard:
    socket: str
    ram_type: str
    ram_slots: int
    id: int | None = None


@dataclass(frozen=True, slots=True)
class Psu:
    power: int
    id: int | None = None


@dataclass(frozen=True, slots=True)
class Ssd:
    form_factor: str
    id: int | None = None


@dataclass(frozen=True, slots=True)
class Configuration:
    cpu: Cpu | None = None
    gpu: Gpu | None = None
    ram: Ram | None = None
    motherboard: Motherboard | None = None
    psu: Psu | None = None
    ssd: Ssd | None = None
    id: int | None = None


__all__ = [
    "Cpu",
    "Gpu",
    "Ram",
    "Motherboard",
    "Psu",
    "Ssd",
    "Configuration",
]
