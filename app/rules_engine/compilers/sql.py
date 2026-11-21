"""Compile compatibility rules into SQLAlchemy conditions.

Numeric thresholds are calculated in Python; SQL only compares columns with
the resulting values. SQL NULL represents an unknown rule result.
"""

from __future__ import annotations

from typing import Iterable

from sqlalchemy import and_, false, literal, not_, null, or_
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql.elements import ColumnElement

from app.models.components import (
    BaseComponentModel, CpuModel, GpuModel, MotherboardModel,
    PsuModel, RamModel, SsdModel,
)
from app.rules_engine.domain import Configuration
from app.rules_engine.evaluator import MISSING, evaluate
from app.rules_engine.expressions import (
    And, Contains, Equal, Field, Greater, GreaterOrEqual, Less, LessOrEqual,
    Not, Or, Predicate, references_target,
)
from app.rules_engine.rule import COLLECTIONS, Rule, linear_terms, number

TARGET_MODELS = {
    "cpu": CpuModel, "gpu": GpuModel, "ram": RamModel,
    "motherboard": MotherboardModel, "psu": PsuModel, "ssd": SsdModel,
}


def _column(model: type[BaseComponentModel], name: str):
    column = getattr(model, name, None)
    if column is None or not hasattr(column, "property"):
        raise ValueError(f"{model.__name__} has no mapped field {name!r}")
    return column


def _predicate(expr: Predicate, target: str, model: type[BaseComponentModel], configuration: Configuration):
    if not references_target(expr, target):
        value = evaluate(expr, configuration)
        return null() if value is MISSING else literal(value)
    if isinstance(expr, (And, Or)):
        combine = and_ if isinstance(expr, And) else or_
        return combine(*(_predicate(part, target, model, configuration) for part in expr.predicates))
    if isinstance(expr, Not):
        return not_(_predicate(expr.predicate, target, model, configuration))
    if isinstance(expr, (Greater, GreaterOrEqual, Less, LessOrEqual)):
        field, factor, offset = None, 0, 0
        for term, coefficient in linear_terms(expr):
            if term is None:
                offset += coefficient
            elif term.component == target:
                field, factor = term.name, coefficient
            else:
                value = evaluate(term, configuration)
                if value is MISSING:
                    return null()
                offset += coefficient * number(value)
        boundary = number(-offset / factor)
        column = _column(model, field)
        operator = type(expr)
        if factor < 0:
            operator = {Greater: Less, GreaterOrEqual: LessOrEqual, Less: Greater, LessOrEqual: GreaterOrEqual}[operator]
        if operator is Greater:
            return column > boundary
        if operator is GreaterOrEqual:
            return column >= boundary
        if operator is Less:
            return column < boundary
        return column <= boundary
    if isinstance(expr, (Equal, Contains)):
        left_target = isinstance(expr.left, Field) and expr.left.component == target
        field = expr.left if left_target else expr.right
        value = evaluate(expr.right if left_target else expr.left, configuration)
        if value is MISSING:
            return null()
        column = _column(model, field.name)
        if isinstance(expr, Equal):
            return column == value
        if left_target:
            if not isinstance(column.type, JSONB):
                raise TypeError("Contains requires a JSONB collection field")
            return column.contains([value])
        if not isinstance(value, COLLECTIONS):
            raise TypeError("Contains requires a collection on the left")
        return column.in_(list(value))
    raise TypeError(f"Unsupported predicate: {type(expr).__name__}")


def compile_sql(expression: Predicate, *, target: str, model: type[BaseComponentModel], configuration: Configuration) -> ColumnElement[bool]:
    expected = TARGET_MODELS.get(target)
    if expected is None:
        raise ValueError(f"Unknown component type: {target!r}")
    if model is not expected:
        raise ValueError(f"Target {target!r} requires model {expected.__name__}")
    return _predicate(expression, target, model, configuration).is_not(false())


def compile_sql_conditions(rules: Iterable[Rule], *, target: str, model: type[BaseComponentModel], configuration: Configuration) -> tuple[ColumnElement[bool], ...]:
    if target not in TARGET_MODELS:
        raise ValueError(f"Unknown component type: {target!r}")
    if model is not TARGET_MODELS[target]:
        raise ValueError(f"Target {target!r} requires model {TARGET_MODELS[target].__name__}")
    return tuple(
        compile_sql(rule.expression, target=target, model=model, configuration=configuration)
        for rule in rules
        if references_target(rule.expression, target)
        and (rule.search_targets is None or target in rule.search_targets)
    )


__all__ = ["compile_sql", "compile_sql_conditions"]
