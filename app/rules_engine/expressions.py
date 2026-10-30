"""Nodes for compatibility rules shared by evaluators and query compilers.

These classes describe a rule; they do not evaluate it or generate queries.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True, slots=True)
class Field:
    """A component attribute, for example Field("cpu", "socket")."""

    component: str
    name: str


@dataclass(frozen=True, slots=True)
class Constant:
    """A literal value used by an expression."""

    value: object


@dataclass(frozen=True, slots=True, init=False)
class Add:
    """The sum of two or more value expressions."""

    terms: tuple[ValueExpr, ...]

    def __init__(self, *terms: ValueExpr) -> None:
        if len(terms) < 2:
            raise ValueError("Add requires at least two terms")
        object.__setattr__(self, "terms", terms)


@dataclass(frozen=True, slots=True)
class Multiply:
    """The product of two value expressions."""

    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True, init=False)
class Coalesce:
    """Use the first available value, including a fallback constant."""

    options: tuple[ValueExpr, ...]

    def __init__(self, *options: ValueExpr) -> None:
        if len(options) < 2:
            raise ValueError("Coalesce requires at least two options")
        object.__setattr__(self, "options", options)


@dataclass(frozen=True, slots=True)
class Equal:
    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True)
class GreaterOrEqual:
    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True)
class Contains:
    """True when the value of ``left`` contains the value of ``right``."""

    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True, init=False)
class And:
    """True when all predicates are true."""

    predicates: tuple[Predicate, ...]

    def __init__(self, *predicates: Predicate) -> None:
        if len(predicates) < 2:
            raise ValueError("And requires at least two predicates")
        object.__setattr__(self, "predicates", predicates)


@dataclass(frozen=True, slots=True, init=False)
class Or:
    """True when at least one predicate is true."""

    predicates: tuple[Predicate, ...]

    def __init__(self, *predicates: Predicate) -> None:
        if len(predicates) < 2:
            raise ValueError("Or requires at least two predicates")
        object.__setattr__(self, "predicates", predicates)


@dataclass(frozen=True, slots=True)
class Not:
    predicate: Predicate


ValueExpr: TypeAlias = Field | Constant | Add | Multiply | Coalesce
Predicate: TypeAlias = Equal | GreaterOrEqual | Contains | And | Or | Not


__all__ = [
    "ValueExpr",
    "Field",
    "Constant",
    "Add",
    "Multiply",
    "Coalesce",
    "Predicate",
    "Equal",
    "GreaterOrEqual",
    "Contains",
    "And",
    "Or",
    "Not",
]
