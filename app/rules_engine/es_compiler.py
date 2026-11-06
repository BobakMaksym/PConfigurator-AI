"""Compile compatibility rules into Elasticsearch filter queries."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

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

Query = dict[str, object]
ALL: Query = {"match_all": {}}
NONE: Query = {"match_none": {}}
TARGETS = {"cpu", "gpu", "ram", "motherboard", "psu", "ssd"}


def _and(*queries: Query) -> Query:
    parts = [query for query in queries if query != ALL]
    if NONE in parts:
        return NONE
    if not parts:
        return ALL
    return parts[0] if len(parts) == 1 else {"bool": {"filter": parts}}


def _or(*queries: Query) -> Query:
    parts = [query for query in queries if query != NONE]
    if ALL in parts:
        return ALL
    if not parts:
        return NONE
    return (
        parts[0]
        if len(parts) == 1
        else {"bool": {"should": parts, "minimum_should_match": 1}}
    )


def _not(query: Query) -> Query:
    if query == ALL:
        return NONE
    if query == NONE:
        return ALL
    return {"bool": {"must_not": [query]}}


def _exists(field: str) -> Query:
    return {"exists": {"field": field}}


def _value(expr: ValueExpr, target: str, configuration: Configuration) -> object:
    if references_target(expr, target):
        raise ValueError("Expected a value independent of the searched component")
    return evaluate(expr, configuration)


def _field(expr: ValueExpr, target: str) -> str:
    if not isinstance(expr, Field) or expr.component != target:
        raise TypeError(f"Expected a field of {target}, got {type(expr).__name__}")
    return expr.name


@dataclass(frozen=True)
class _Truth:
    true: Query
    false: Query


def _comparison(
    expr: GreaterOrEqual, target: str, configuration: Configuration
) -> _Truth:
    comparison = numeric_comparison(expr, target, configuration)
    if comparison is MISSING:
        return _Truth(NONE, NONE)
    if isinstance(comparison, bool):
        return _Truth(ALL, NONE) if comparison else _Truth(NONE, ALL)
    field = comparison.field
    true_range = {"range": {field: {comparison.operator: comparison.value}}}
    false_operator = "lt" if comparison.operator == "gte" else "gt"
    false_range = {"range": {field: {false_operator: comparison.value}}}
    return _Truth(true_range, _and(_exists(field), false_range))


def _predicate(expr: Predicate, target: str, configuration: Configuration) -> _Truth:
    if not references_target(expr, target):
        result = evaluate(expr, configuration)
        if result is MISSING:
            return _Truth(NONE, NONE)
        return _Truth(ALL, NONE) if result is True else _Truth(NONE, ALL)

    if isinstance(expr, Equal):
        left_target = references_target(expr.left, target)
        right_target = references_target(expr.right, target)
        if left_target == right_target:
            raise TypeError("Equality needs exactly one target field")
        field = _field(expr.left if left_target else expr.right, target)
        value = _value(expr.right if left_target else expr.left, target, configuration)
        if value is MISSING or value is None:
            return _Truth(NONE, NONE)
        term = {"term": {field: value}}
        return _Truth(term, _and(_exists(field), _not(term)))

    if isinstance(expr, Contains):
        left_target = references_target(expr.left, target)
        right_target = references_target(expr.right, target)
        if left_target == right_target:
            raise TypeError("Contains needs exactly one target field")
        if left_target:
            field = _field(expr.left, target)
            value = _value(expr.right, target, configuration)
            if value is MISSING or value is None:
                return _Truth(NONE, NONE)
            term = {"term": {field: value}}
            # The only target-side collection in the current rules is the
            # required CPU supported_ram_types array; [] means known false.
            if field != "supported_ram_types" or target != "cpu":
                raise TypeError("Unknown target collection semantics")
            return _Truth(term, _not(term))
        field = _field(expr.right, target)
        values = _value(expr.left, target, configuration)
        if values is MISSING or values is None:
            return _Truth(NONE, NONE)
        if not isinstance(values, (list, tuple, set, frozenset)):
            raise TypeError("Contains needs a collection on the left")
        matches = {"terms": {field: list(values)}} if values else NONE
        return _Truth(matches, _and(_exists(field), _not(matches)))

    if isinstance(expr, GreaterOrEqual):
        return _comparison(expr, target, configuration)
    if isinstance(expr, And):
        parts = [_predicate(part, target, configuration) for part in expr.predicates]
        return _Truth(
            _and(*(part.true for part in parts)), _or(*(part.false for part in parts))
        )
    if isinstance(expr, Or):
        parts = [_predicate(part, target, configuration) for part in expr.predicates]
        return _Truth(
            _or(*(part.true for part in parts)), _and(*(part.false for part in parts))
        )
    if isinstance(expr, Not):
        part = _predicate(expr.predicate, target, configuration)
        return _Truth(part.false, part.true)
    raise TypeError(f"Unsupported predicate: {type(expr).__name__}")


def compile_es_conditions(
    rules: Iterable[Rule], *, target: str, configuration: Configuration
) -> tuple[Query, ...]:
    """Keep candidates unless a rule involving the target is known false."""
    if target not in TARGETS:
        raise ValueError(f"Unknown component type: {target!r}")
    return tuple(
        _not(_predicate(rule.expression, target, configuration).false)
        for rule in rules
        if references_target(rule.expression, target)
    )


__all__ = ["compile_es_conditions"]
