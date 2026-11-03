"""Compatibility rules expressed with the shared expression tree."""

from __future__ import annotations

from app.rules_engine.expressions import (
    Add,
    Coalesce,
    Constant,
    Contains,
    Equal,
    Field,
    GreaterOrEqual,
    Multiply,
)
from app.rules_engine.rule import Rule


RULES: list[Rule] = [
    Rule(
        code="cpu_motherboard_socket",
        expression=Equal(
            Field("cpu", "socket"),
            Field("motherboard", "socket"),
        ),
        error_message="Несумісні сокети CPU і материнської плати",
    ),
    Rule(
        code="cpu_ram_type",
        expression=Contains(
            Field("cpu", "supported_ram_types"),
            Field("ram", "type"),
        ),
        error_message="CPU не підтримує тип вибраної RAM",
    ),
    Rule(
        code="cpu_motherboard_ram_type",
        expression=Contains(
            Field("cpu", "supported_ram_types"),
            Field("motherboard", "ram_type"),
        ),
        error_message="CPU не підтримує тип RAM материнської плати",
    ),
    Rule(
        code="ram_motherboard_type",
        expression=Equal(
            Field("ram", "type"),
            Field("motherboard", "ram_type"),
        ),
        error_message="Тип RAM не збігається з типом материнської плати",
    ),
    # Rule(
    #     code="psu_power_sufficiency",
    #     expression=GreaterOrEqual(
    #         Field("psu", "power"),
    #         Multiply(
    #             Constant(1.2),
    #             Add(
    #                 Coalesce(
    #                     Field("cpu", "tdp_max"),
    #                     Field("cpu", "tdp_base"),
    #                     Constant(0),
    #                 ),
    #                 Coalesce(
    #                     Field("gpu", "power_consumption"),
    #                     Constant(0),
    #                 ),
    #                 Constant(80),  # estimated motherboard consumption, W
    #             ),
    #         ),
    #     ),
    #     error_message="Недостатня потужність БЖ для вибраних компонентів",
    # ),
]


__all__ = ["Rule", "RULES"]
