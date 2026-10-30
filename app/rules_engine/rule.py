"""A compatibility expression and its user-facing metadata."""

from __future__ import annotations

from dataclasses import dataclass

from app.rules_engine.expressions import Predicate


@dataclass(frozen=True, slots=True)
class Rule:
    code: str
    expression: Predicate
    error_message: str


__all__ = ["Rule"]
