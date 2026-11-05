"""Compile compatibility expressions into SQLAlchemy WHERE conditions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from sqlalchemy import and_, false, func, literal, not_, null, or_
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
from app.rules_engine.domain import Configuration
from app.rules_engine.evaluator import MISSING, evaluate
from app.rules_engine.expressions import (
    Add,
    And,
    Coalesce,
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
from app.rules_engine.rule import Rule


_TARGET_MODELS: dict[str, type[BaseComponentModel]] = {
    "cpu": CpuModel,
    "gpu": GpuModel,
    "ram": RamModel,
    "motherboard": MotherboardModel,
    "psu": PsuModel,
    "ssd": SsdModel,
}


@dataclass(frozen=True)
class _CompiledValue:
    sql: ColumnElement
    known_value: object = MISSING
    missing: bool = False


def _references_target(expr: ValueExpr | Predicate, target: str) -> bool:
    if isinstance(expr, Field):
        return expr.component == target
    if isinstance(expr, Constant):
        return False
    if isinstance(expr, Add):
        return any(_references_target(term, target) for term in expr.terms)
    if isinstance(expr, Multiply):
        return _references_target(expr.left, target) or _references_target(
            expr.right, target
        )
    if isinstance(expr, Coalesce):
        return any(_references_target(option, target) for option in expr.options)
    if isinstance(expr, (Equal, GreaterOrEqual, Contains)):
        return _references_target(expr.left, target) or _references_target(
            expr.right, target
        )
    if isinstance(expr, (And, Or)):
        return any(_references_target(part, target) for part in expr.predicates)
    if isinstance(expr, Not):
        return _references_target(expr.predicate, target)
    raise TypeError(f"Unsupported expression type: {type(expr).__name__}")


def _compile_value(
    expr: ValueExpr,
    *,
    target: str,
    model: type[BaseComponentModel],
    configuration: Configuration,
) -> _CompiledValue:
    # Resolve subtrees that do not use the searched component in Python.
    if not _references_target(expr, target):
        value = evaluate(expr, configuration)
        if value is MISSING or value is None:
            return _CompiledValue(null(), missing=True)
        if isinstance(value, (list, tuple, set, frozenset, dict)):
            json_value = list(value) if not isinstance(value, (list, dict)) else value
            return _CompiledValue(
                literal(json_value, type_=JSONB()), known_value=value
            )
        return _CompiledValue(literal(value), known_value=value)

    if isinstance(expr, Field):
        if not hasattr(model, expr.name):
            raise ValueError(f"{model.__name__} has no field {expr.name!r}")
        return _CompiledValue(getattr(model, expr.name))

    if isinstance(expr, Add):
        parts = [
            _compile_value(term, target=target, model=model, configuration=configuration)
            for term in expr.terms
        ]
        if any(part.missing for part in parts):
            return _CompiledValue(null(), missing=True)
        return _CompiledValue(sum((part.sql for part in parts), literal(0)))

    if isinstance(expr, Multiply):
        left = _compile_value(
            expr.left, target=target, model=model, configuration=configuration
        )
        right = _compile_value(
            expr.right, target=target, model=model, configuration=configuration
        )
        if left.missing or right.missing:
            return _CompiledValue(null(), missing=True)
        return _CompiledValue(left.sql * right.sql)

    if isinstance(expr, Coalesce):
        options = [
            _compile_value(option, target=target, model=model, configuration=configuration)
            for option in expr.options
        ]
        if all(option.missing for option in options):
            return _CompiledValue(null(), missing=True)
        return _CompiledValue(func.coalesce(*(option.sql for option in options)))

    raise TypeError(f"Unsupported value expression type: {type(expr).__name__}")


def _compile_predicate(
    expr: Predicate,
    *,
    target: str,
    model: type[BaseComponentModel],
    configuration: Configuration,
) -> ColumnElement[bool]:
    if not _references_target(expr, target):
        result = evaluate(expr, configuration)
        return null() if result is MISSING else literal(result)

    if isinstance(expr, (Equal, GreaterOrEqual, Contains)):
        left = _compile_value(
            expr.left, target=target, model=model, configuration=configuration
        )
        right = _compile_value(
            expr.right, target=target, model=model, configuration=configuration
        )
        if left.missing or right.missing:
            return null()
        if isinstance(expr, Equal):
            return left.sql == right.sql
        if isinstance(expr, GreaterOrEqual):
            return left.sql >= right.sql

        if left.known_value is not MISSING:
            if not isinstance(left.known_value, (list, tuple, set, frozenset, dict)):
                raise TypeError("Contains needs a collection on the left")
            return right.sql.in_(list(left.known_value))

        if not isinstance(left.sql.type, JSONB):
            raise TypeError("Contains needs a JSONB field on the left")
        if right.known_value is not MISSING:
            return left.sql.contains([right.known_value])
        return left.sql.has_key(right.sql)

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
    """Return a WHERE condition that excludes only known incompatibilities.

    SQL NULL represents a rule that cannot yet be evaluated. ``IS NOT FALSE``
    keeps such candidates, matching the evaluator's MISSING result.
    The searched component is always read from ``model``, even if an old
    component is present in ``configuration``.
    """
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
            rule.expression,
            target=target,
            model=model,
            configuration=configuration,
        )
        for rule in rules
        if _references_target(rule.expression, target)
    )


__all__ = ["compile_sql", "compile_sql_conditions"]
