"""Compile compatibility rules to SQLAlchemy field-to-value conditions."""

from __future__ import annotations

from typing import Iterable

from sqlalchemy import and_, false, literal, not_, null, or_
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql.elements import ColumnElement

from app.models.components import (
    BaseComponentModel,
    CpuModel,
    GpuModel,
    MotherboardModel,
    PsuModel,
    RamModel,
    SsdModel,
)
from app.rules_engine.compiler_common import numeric_comparison, references_target
from app.rules_engine.domain import Configuration
from app.rules_engine.evaluator import MISSING, evaluate
from app.rules_engine.expressions import (
    And,
    Contains,
    Equal,
    Field,
    GreaterOrEqual,
    Not,
    Or,
    Predicate,
    ValueExpr,
)
from app.rules_engine.rule import Rule

_TARGET_MODELS: dict[str, type[BaseComponentModel]] = {
    "cpu": CpuModel,
    "gpu": GpuModel,
    "ram": RamModel,
    "motherboard": MotherboardModel,
    "psu": PsuModel,
    "ssd": SsdModel,
}


def _column(model: type[BaseComponentModel], name: str) -> ColumnElement:
    if not hasattr(model, name):
        raise ValueError(f"{model.__name__} has no field {name!r}")
    return getattr(model, name)


def _value(
    expr: ValueExpr,
    *,
    target: str,
    model: type[BaseComponentModel],
    configuration: Configuration,
) -> tuple[ColumnElement, object]:
    if not references_target(expr, target):
        value = evaluate(expr, configuration)
        if value is MISSING:
            return null(), MISSING
        if isinstance(value, (list, tuple, set, frozenset, dict)):
            json_value = list(value) if not isinstance(value, (list, dict)) else value
            return literal(json_value, type_=JSONB()), value
        return literal(value), value
    if isinstance(expr, Field):
        return _column(model, expr.name), MISSING
    raise TypeError("Candidate arithmetic must be resolved in Python before querying")


def _compile_predicate(
    expr: Predicate,
    *,
    target: str,
    model: type[BaseComponentModel],
    configuration: Configuration,
) -> ColumnElement[bool]:
    if not references_target(expr, target):
        result = evaluate(expr, configuration)
        return null() if result is MISSING else literal(result)

    if isinstance(expr, GreaterOrEqual):
        comparison = numeric_comparison(expr, target, configuration)
        if comparison is MISSING:
            return null()
        if isinstance(comparison, bool):
            return literal(comparison)
        column = _column(model, comparison.field)
        return (
            column >= comparison.value
            if comparison.operator == "gte"
            else column <= comparison.value
        )

    if isinstance(expr, (Equal, Contains)):
        left_target = references_target(expr.left, target)
        right_target = references_target(expr.right, target)
        if left_target == right_target:
            raise TypeError("Comparison needs exactly one candidate field")
        left, left_value = _value(
            expr.left, target=target, model=model, configuration=configuration
        )
        right, right_value = _value(
            expr.right, target=target, model=model, configuration=configuration
        )
        if (left_target and right_value is MISSING) or (
            right_target and left_value is MISSING
        ):
            return null()
        if isinstance(expr, Equal):
            return left == right
        if left_target:
            if not isinstance(left.type, JSONB):
                raise TypeError("Contains needs a JSONB field on the left")
            return left.contains([right_value])
        if not isinstance(left_value, (list, tuple, set, frozenset, dict)):
            raise TypeError("Contains needs a collection on the left")
        return right.in_(list(left_value))

    if isinstance(expr, And):
        return and_(
            *(
                _compile_predicate(
                    part, target=target, model=model, configuration=configuration
                )
                for part in expr.predicates
            )
        )
    if isinstance(expr, Or):
        return or_(
            *(
                _compile_predicate(
                    part, target=target, model=model, configuration=configuration
                )
                for part in expr.predicates
            )
        )
    if isinstance(expr, Not):
        return not_(
            _compile_predicate(
                expr.predicate, target=target, model=model, configuration=configuration
            )
        )
    raise TypeError(f"Unsupported predicate type: {type(expr).__name__}")


def compile_sql(
    expression: Predicate,
    *,
    target: str,
    model: type[BaseComponentModel],
    configuration: Configuration,
) -> ColumnElement[bool]:
    """Exclude only known incompatibilities; missing data remains eligible."""
    expected_model = _TARGET_MODELS.get(target)
    if expected_model is None:
        raise ValueError(f"Unknown component type: {target!r}")
    if model is not expected_model:
        raise ValueError(f"Target {target!r} requires model {expected_model.__name__}")
    predicate = _compile_predicate(
        expression, target=target, model=model, configuration=configuration
    )
    return predicate.is_not(false())


def compile_sql_conditions(
    rules: Iterable[Rule],
    *,
    target: str,
    model: type[BaseComponentModel],
    configuration: Configuration,
) -> tuple[ColumnElement[bool], ...]:
    """Compile only rules that involve the searched component."""
    return tuple(
        compile_sql(
            rule.expression, target=target, model=model, configuration=configuration
        )
        for rule in rules
        if references_target(rule.expression, target)
    )


__all__ = ["compile_sql", "compile_sql_conditions"]
