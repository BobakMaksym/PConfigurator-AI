"""Validate rules and prepare their numeric terms before searching."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from rich import print

from app.rules_engine.expressions import (
    Add,
    And,
    Constant,
    Contains,
    Equal,
    Field,
    Greater,
    GreaterOrEqual,
    Less,
    LessOrEqual,
    Multiply,
    Not,
    NumericPredicate,
    Or,
    Predicate,
    ValueExpr,
    fields,
)

TARGETS = frozenset({"cpu", "gpu", "ram", "motherboard", "psu", "ssd"})
COLLECTIONS = (list, tuple, set, frozenset)


def number(value: object) -> int | float:
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("Numeric rules require finite numbers")
    return value


def _terms(expr: ValueExpr, factor: int | float = 1):
    """Flatten arithmetic into (field, coefficient); None denotes a constant."""
    if isinstance(expr, Field):
        yield expr, factor
    elif isinstance(expr, Constant):
        yield None, factor * number(expr.value)
    elif isinstance(expr, Add):
        for term in expr.terms:
            yield from _terms(term, factor)
    elif isinstance(expr, Multiply):
        constant, operand = (
            (expr.left, expr.right)
            if isinstance(expr.left, Constant)
            else (expr.right, expr.left)
        )
        if not isinstance(constant, Constant):
            raise ValueError("Multiply requires a numeric Constant on one side")
        yield from _terms(operand, factor * number(constant.value))
    else:
        raise TypeError(f"Unsupported numeric expression: {type(expr).__name__}")


@lru_cache(maxsize=256)
def linear_terms(
    expr: NumericPredicate,
) -> tuple[tuple[Field | None, int | float], ...]:
    """Prepare left - right once; all potential targets must be supported."""
    coefficients = {}
    for field, factor in (*_terms(expr.left), *_terms(expr.right, -1)):
        coefficients[field] = coefficients.get(field, 0) + factor
    components = set()
    for field, factor in coefficients.items():
        number(factor)
        if field is not None:
            if field.component in components:
                raise ValueError(
                    "Numeric comparison supports only one field per component"
                )
            if factor == 0:
                raise ValueError("Numeric rule cannot cancel a component field")
            components.add(field.component)
    return tuple(coefficients.items())


def _operand(expr: ValueExpr, *, collection: bool = False) -> None:
    if isinstance(expr, Field):
        return
    if not isinstance(expr, Constant):
        raise ValueError("Equal and Contains operands must be Field or Constant")
    if collection and not isinstance(expr.value, COLLECTIONS):
        raise ValueError("Contains requires a collection on the left")
    for value in expr.value if collection else (expr.value,):
        if type(value) not in (str, bool):
            number(value)


def _validate(expr: Predicate) -> None:
    if isinstance(expr, (And, Or)):
        for part in expr.predicates:
            _validate(part)
    elif isinstance(expr, Not):
        _validate(expr.predicate)
    elif isinstance(
        expr, (Equal, Contains, Greater, GreaterOrEqual, Less, LessOrEqual)
    ):
        left = {field.component for field in fields(expr.left)}
        right = {field.component for field in fields(expr.right)}
        if repeated := left & right:
            raise ValueError(
                "A comparison cannot reference the same component type on both "
                f"sides: {', '.join(sorted(repeated))}"
            )
        if isinstance(expr, (Greater, GreaterOrEqual, Less, LessOrEqual)):
            linear_terms(expr)
        else:
            _operand(expr.left, collection=isinstance(expr, Contains))
            _operand(expr.right)
    else:
        raise TypeError(f"Unsupported predicate: {type(expr).__name__}")


@dataclass(frozen=True, slots=True)
class Rule:
    code: str
    expression: Predicate
    error_message: str
    search_targets: frozenset[str] | None = None
    # search_targets allows you to apply a rule only when you are searching for a component listed there

    def __post_init__(self) -> None:
        try:
            referenced_fields = fields(self.expression)
            for field in referenced_fields:
                print(field, type(field))
                if field.component not in TARGETS:
                    raise ValueError(f"Unknown component type: {field.component!r}")
                if not isinstance(field.name, str) or not field.name:
                    raise ValueError("Field name must be a nonempty string")
            if self.search_targets is not None:
                if (
                    not isinstance(self.search_targets, frozenset)
                    or not self.search_targets
                ):
                    raise ValueError("search_targets must be a nonempty frozenset")
                if not self.search_targets <= {
                    field.component for field in referenced_fields
                }:
                    raise ValueError(
                        "search_targets must reference components in the rule"
                    )
            _validate(self.expression)
        except (TypeError, ValueError) as error:
            raise ValueError(f"Rule {self.code!r}: {error}") from error


__all__ = ["Rule"]
