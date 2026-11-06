"""Resolve compatibility arithmetic in Python before compiling a query."""

from __future__ import annotations

from dataclasses import dataclass

from app.rules_engine.domain import Configuration
from app.rules_engine.evaluator import MISSING, evaluate
from app.rules_engine.expressions import (
    Add,
    And,
    Constant,
    Contains,
    Equal,
    Field,
    GreaterOrEqual,
    Multiply,
    Not,
    Or,
    Predicate,
    ValueExpr,
)


def references_target(expr: ValueExpr | Predicate, target: str) -> bool:
    if isinstance(expr, Field):
        return expr.component == target
    if isinstance(expr, Constant):
        return False
    if isinstance(expr, Add):
        return any(references_target(term, target) for term in expr.terms)
    if isinstance(expr, Multiply):
        return references_target(expr.left, target) or references_target(
            expr.right, target
        )
    if isinstance(expr, (Equal, GreaterOrEqual, Contains)):
        return references_target(expr.left, target) or references_target(
            expr.right, target
        )
    if isinstance(expr, (And, Or)):
        return any(references_target(part, target) for part in expr.predicates)
    if isinstance(expr, Not):
        return references_target(expr.predicate, target)
    raise TypeError(f"Unsupported expression type: {type(expr).__name__}")


@dataclass(frozen=True, slots=True)
class NumericComparison:
    field: str
    operator: str  # gte or lte
    value: int | float


@dataclass(frozen=True, slots=True)
class _LinearValue:
    field: str | None
    factor: float
    offset: float


def _numeric_value(
    expr: ValueExpr, target: str, configuration: Configuration
) -> _LinearValue | object:
    if not references_target(expr, target):
        value = evaluate(expr, configuration)
        if value is MISSING or value is None:
            return MISSING
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Numeric rule requires numbers")
        return _LinearValue(None, 0, float(value))

    if isinstance(expr, Field):
        return _LinearValue(expr.name, 1, 0)

    if isinstance(expr, Add):
        parts = [_numeric_value(term, target, configuration) for term in expr.terms]
        if any(part is MISSING for part in parts):
            return MISSING
        fields = {part.field for part in parts if part.field is not None}
        if len(fields) > 1:
            raise TypeError("Numeric rule cannot combine different target fields")
        return _LinearValue(
            next(iter(fields), None),
            sum(part.factor for part in parts),
            sum(part.offset for part in parts),
        )

    if isinstance(expr, Multiply):
        left = _numeric_value(expr.left, target, configuration)
        right = _numeric_value(expr.right, target, configuration)
        if left is MISSING or right is MISSING:
            return MISSING
        if left.field is not None and right.field is not None:
            raise TypeError("Numeric rule cannot multiply two target fields")
        return _LinearValue(
            left.field or right.field,
            left.factor * right.offset + right.factor * left.offset,
            left.offset * right.offset,
        )

    raise TypeError(f"Unsupported numeric expression: {type(expr).__name__}")


def numeric_comparison(
    expr: GreaterOrEqual, target: str, configuration: Configuration
) -> NumericComparison | bool | object:
    """Turn a numeric rule into one candidate-field comparison or MISSING."""
    left = _numeric_value(expr.left, target, configuration)
    right = _numeric_value(expr.right, target, configuration)
    if left is MISSING or right is MISSING:
        return MISSING
    fields = {field for field in (left.field, right.field) if field is not None}
    if len(fields) > 1:
        raise TypeError("Numeric comparison needs at most one target field")
    factor = left.factor - right.factor
    offset = left.offset - right.offset
    if factor == 0:
        if fields:
            raise TypeError("Numeric rule cannot cancel the candidate field")
        return offset >= 0
    boundary = -offset / factor
    return NumericComparison(
        next(iter(fields)),
        "gte" if factor > 0 else "lte",
        int(boundary) if boundary.is_integer() else boundary,
    )


__all__ = ["NumericComparison", "numeric_comparison", "references_target"]
