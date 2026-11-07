"""Evaluate compatibility expressions against a build with loaded components."""

from __future__ import annotations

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
    Or,
    Predicate,
    ValueExpr,
)

MISSING = object()


def evaluate(expr: ValueExpr | Predicate, build: object) -> object:
    """Return a value, a boolean result, or MISSING when required data is absent.

    A missing component, attribute, or ``None`` field value is unknown. For
    boolean expressions, a known False determines And and a known True
    determines Or even when another operand is unknown.
    """
    if isinstance(expr, Constant):
        return expr.value

    if isinstance(expr, Field):
        component = getattr(build, expr.component, MISSING)
        if component is MISSING or component is None:
            return MISSING
        value = getattr(component, expr.name, MISSING)
        return MISSING if value is None else value

    if isinstance(expr, Add):
        values = [evaluate(term, build) for term in expr.terms]
        if any(value is MISSING for value in values):
            return MISSING
        return sum(values)

    if isinstance(expr, Multiply):
        left = evaluate(expr.left, build)
        right = evaluate(expr.right, build)
        if left is MISSING or right is MISSING:
            return MISSING
        return left * right

    if isinstance(expr, (Equal, Greater, GreaterOrEqual, Less, LessOrEqual, Contains)):
        left = evaluate(expr.left, build)
        right = evaluate(expr.right, build)
        if left is MISSING or right is MISSING:
            return MISSING
        if isinstance(expr, Equal):
            return left == right
        if isinstance(expr, GreaterOrEqual):
            return left >= right
        if isinstance(expr, Greater):
            return left > right
        if isinstance(expr, LessOrEqual):
            return left <= right
        if isinstance(expr, Less):
            return left < right
        return right in left

    if isinstance(expr, And):
        unknown = False
        for predicate in expr.predicates:
            result = evaluate(predicate, build)
            if result is False:
                return False
            if result is MISSING:
                unknown = True
        return MISSING if unknown else True

    if isinstance(expr, Or):
        unknown = False
        for predicate in expr.predicates:
            result = evaluate(predicate, build)
            if result is True:
                return True
            if result is MISSING:
                unknown = True
        return MISSING if unknown else False

    if isinstance(expr, Not):
        result = evaluate(expr.predicate, build)
        return MISSING if result is MISSING else not result

    raise TypeError(f"Unsupported expression type: {type(expr).__name__}")


__all__ = ["MISSING", "evaluate"]
