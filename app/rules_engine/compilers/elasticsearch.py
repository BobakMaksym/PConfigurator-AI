"""Compile compatibility rules into Elasticsearch filter queries."""

from __future__ import annotations

from typing import Iterable

from app.rules_engine.domain import Configuration
from app.rules_engine.evaluator import MISSING, evaluate
from app.rules_engine.expressions import (
    And,
    Contains,
    Equal,
    Field,
    Greater,
    GreaterOrEqual,
    Less,
    LessOrEqual,
    Not,
    NumericPredicate,
    Or,
    Predicate,
    references_target,
)
from app.rules_engine.rule import COLLECTIONS, TARGETS, Rule, linear_terms, number

Query = dict[str, object]
ALL: Query = {"match_all": {}}
NONE: Query = {"match_none": {}}
OPPOSITE_RANGE = {"gt": "lte", "gte": "lt", "lt": "gte", "lte": "gt"}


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
    if query.keys() == {"range"}:
        # Rule fields are present in every candidate document, so the
        # complementary range is equivalent to must_not around a range.
        field, limits = next(iter(query["range"].items()))
        operator, value = next(iter(limits.items()))
        return {"range": {field: {OPPOSITE_RANGE[operator]: value}}}
    if query.keys() == {"bool"} and query["bool"].keys() == {"must_not"}:
        parts = query["bool"]["must_not"]
        if len(parts) == 1:
            return parts[0]
    return {"bool": {"must_not": [query]}}


def _exists(field: str) -> Query:
    return {"exists": {"field": field}}


def _range(expr: NumericPredicate, target: str, configuration: object, expected: bool) -> Query:
    """Substitute selected components into a prepared linear comparison."""
    field, factor, offset = None, 0, 0
    for term, coefficient in linear_terms(expr):
        if term is None:
            offset += coefficient
        elif term.component == target:
            field, factor = term.name, coefficient
        else:
            value = evaluate(term, configuration)
            if value is MISSING:
                return NONE
            offset += coefficient * number(value)
    # Called only for comparisons referencing target; Rule guarantees one field.
    operator = {Greater: "gt", GreaterOrEqual: "gte", Less: "lt", LessOrEqual: "lte"}[type(expr)]
    if factor < 0:
        operator = {"gt": "lt", "gte": "lte", "lt": "gt", "lte": "gte"}[operator]
    if not expected:
        operator = OPPOSITE_RANGE[operator]
    return {"range": {field: {operator: number(-offset / factor)}}}


def _match(
    expr: Predicate, target: str, configuration: Configuration, expected: bool
) -> Query:
    """Match only known True or known False; unknown matches neither.

    Contains(field, value) requires an always-present collection field in the
    index. This contract applies to any component/field, including empty arrays.
    """
    if not references_target(expr, target):
        result = evaluate(expr, configuration)
        return ALL if result is expected else NONE

    if isinstance(expr, (And, Or)):
        # And is false if any child is false; Or is false if all are false.
        combine = _and if isinstance(expr, And) == expected else _or
        return combine(*(
            _match(part, target, configuration, expected)
            for part in expr.predicates
        ))
    if isinstance(expr, Not):
        return _match(expr.predicate, target, configuration, not expected)

    if isinstance(expr, (Greater, GreaterOrEqual, Less, LessOrEqual)):
        return _range(expr, target, configuration, expected)

    if isinstance(expr, (Equal, Contains)):
        left_target = isinstance(expr.left, Field) and expr.left.component == target
        field = expr.left if left_target else expr.right
        value = evaluate(expr.right if left_target else expr.left, configuration)
        if value is MISSING:
            return NONE
        if isinstance(expr, Contains) and not left_target:
            if not isinstance(value, COLLECTIONS):
                raise TypeError("Contains requires a collection on the left")
            matches = {"terms": {field.name: list(value)}} if value else NONE
        else:
            matches = {"term": {field.name: value}}
        if expected:
            return matches
        # The array field is required; a non-matching array (including []) is false.
        if isinstance(expr, Contains) and left_target:
            return _not(matches)
        return _and(_exists(field.name), _not(matches))
    raise TypeError(f"Unsupported predicate: {type(expr).__name__}")


def compile_es_conditions(
    rules: Iterable[Rule], *, target: str, configuration: Configuration
) -> tuple[Query, ...]:
    """Keep candidates unless an applicable rule is known false."""
    if target not in TARGETS:
        raise ValueError(f"Unknown component type: {target!r}")
    return tuple(
        _not(_match(rule.expression, target, configuration, expected=False))
        for rule in rules
        if references_target(rule.expression, target)
        and (rule.search_targets is None or target in rule.search_targets)
    )


__all__ = ["compile_es_conditions"]
