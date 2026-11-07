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


@dataclass(frozen=True, slots=True)
class Equal:
    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True)
class GreaterOrEqual:
    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True)
class Greater:
    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True)
class LessOrEqual:
    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True)
class Less:
    left: ValueExpr
    right: ValueExpr


@dataclass(frozen=True, slots=True)
class Contains:
    """Membership: left is a collection, right is a scalar.

    For Elasticsearch, a collection field must always be present in indexed
    documents; an empty array is known false. Optional arrays are unsupported.
    """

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


ValueExpr: TypeAlias = Field | Constant | Add | Multiply
NumericPredicate: TypeAlias = Greater | GreaterOrEqual | Less | LessOrEqual
Predicate: TypeAlias = Equal | NumericPredicate | Contains | And | Or | Not


def fields(expr: ValueExpr | Predicate) -> frozenset[Field]:
    """Collect field references, including inside arithmetic and boolean nodes."""
    if isinstance(expr, Field):
        return frozenset((expr,))
    if isinstance(expr, Constant):
        return frozenset()
    if isinstance(expr, (Multiply, Equal, Greater, GreaterOrEqual, Less, LessOrEqual, Contains)):
        return fields(expr.left) | fields(expr.right)
    if isinstance(expr, (Add, And, Or)):
        parts = expr.terms if isinstance(expr, Add) else expr.predicates
        return frozenset().union(*(fields(part) for part in parts))
    if isinstance(expr, Not):
        return fields(expr.predicate)
    raise TypeError(f"Unsupported expression: {type(expr).__name__}")


def references_target(expr: ValueExpr | Predicate, target: str) -> bool:
    return any(field.component == target for field in fields(expr))


__all__ = [
    "fields",
    "references_target",
    "ValueExpr",
    "Field",
    "Constant",
    "Add",
    "Multiply",
    "Predicate",
    "Equal",
    "NumericPredicate",
    "Greater",
    "GreaterOrEqual",
    "Less",
    "LessOrEqual",
    "Contains",
    "And",
    "Or",
    "Not",
]
