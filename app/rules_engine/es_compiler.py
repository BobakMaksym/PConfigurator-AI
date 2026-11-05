"""Compile compatibility rules into Elasticsearch filter queries."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Iterable

from app.rules_engine.domain import Configuration
from app.rules_engine.evaluator import MISSING, evaluate
from app.rules_engine.expressions import (
    Add, And, Coalesce, Constant, Contains, Equal, Field,
    GreaterOrEqual, Multiply, Not, Or, Predicate, ValueExpr,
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
    return parts[0] if len(parts) == 1 else {"bool": {"should": parts, "minimum_should_match": 1}}


def _not(query: Query) -> Query:
    if query == ALL:
        return NONE
    if query == NONE:
        return ALL
    return {"bool": {"must_not": [query]}}


def _exists(field: str) -> Query:
    return {"exists": {"field": field}}


def _references_target(expr: ValueExpr | Predicate, target: str) -> bool:
    if isinstance(expr, Field):
        return expr.component == target
    if isinstance(expr, Constant):
        return False
    if isinstance(expr, Add):
        return any(_references_target(term, target) for term in expr.terms)
    if isinstance(expr, Multiply):
        return _references_target(expr.left, target) or _references_target(expr.right, target)
    if isinstance(expr, Coalesce):
        return any(_references_target(option, target) for option in expr.options)
    if isinstance(expr, (Equal, GreaterOrEqual, Contains)):
        return _references_target(expr.left, target) or _references_target(expr.right, target)
    if isinstance(expr, (And, Or)):
        return any(_references_target(part, target) for part in expr.predicates)
    if isinstance(expr, Not):
        return _references_target(expr.predicate, target)
    raise TypeError(f"Unsupported expression: {type(expr).__name__}")


def _value(expr: ValueExpr, target: str, configuration: Configuration) -> object:
    if _references_target(expr, target):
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


@dataclass(frozen=True)
class _NumericCase:
    guard: Query
    field: str | None
    factor: float
    offset: float


def _numeric_cases(expr: ValueExpr, target: str, configuration: Configuration) -> list[_NumericCase]:
    """Split a numeric expression into guarded, one-field linear cases."""
    if not _references_target(expr, target):
        value = evaluate(expr, configuration)
        if value is MISSING or value is None:
            return []
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Numeric rule requires numbers")
        return [_NumericCase(ALL, None, 0, float(value))]
    if isinstance(expr, Field):
        field = _field(expr, target)
        return [_NumericCase(_exists(field), field, 1, 0)]
    if isinstance(expr, Coalesce):
        cases: list[_NumericCase] = []
        previous_missing = ALL
        for option in expr.options:
            option_cases = _numeric_cases(option, target, configuration)
            cases.extend(
                _NumericCase(_and(previous_missing, case.guard), case.field, case.factor, case.offset)
                for case in option_cases
            )
            if not _references_target(option, target):
                if option_cases:
                    break
            elif isinstance(option, Field):
                previous_missing = _and(previous_missing, _not(_exists(option.name)))
            else:
                raise TypeError("Coalesce supports target fields and known values")
        return cases
    if isinstance(expr, Add):
        groups = [_numeric_cases(term, target, configuration) for term in expr.terms]
        result = []
        for combination in product(*groups):
            fields = {case.field for case in combination if case.field is not None}
            if len(fields) > 1:
                raise TypeError("Numeric rule cannot combine different target fields")
            result.append(_NumericCase(
                _and(*(case.guard for case in combination)),
                next(iter(fields), None),
                sum(case.factor for case in combination),
                sum(case.offset for case in combination),
            ))
        return result
    if isinstance(expr, Multiply):
        result = []
        for left, right in product(
            _numeric_cases(expr.left, target, configuration),
            _numeric_cases(expr.right, target, configuration),
        ):
            if left.field is not None and right.field is not None:
                raise TypeError("Numeric rule cannot multiply two target fields")
            field = left.field or right.field
            factor = left.factor * right.offset + right.factor * left.offset
            result.append(_NumericCase(
                _and(left.guard, right.guard), field, factor, left.offset * right.offset
            ))
        return result
    raise TypeError(f"Unsupported numeric expression: {type(expr).__name__}")


def _comparison(expr: GreaterOrEqual, target: str, configuration: Configuration) -> _Truth:
    true_cases: list[Query] = []
    false_cases: list[Query] = []
    for left, right in product(
        _numeric_cases(expr.left, target, configuration),
        _numeric_cases(expr.right, target, configuration),
    ):
        fields = {field for field in (left.field, right.field) if field is not None}
        if len(fields) > 1:
            raise TypeError("Numeric comparison needs at most one target field")
        field = next(iter(fields), None)
        guard = _and(left.guard, right.guard)
        factor = left.factor - right.factor
        offset = left.offset - right.offset
        if factor == 0:
            (true_cases if offset >= 0 else false_cases).append(guard)
            continue
        boundary = -offset / factor
        true_op, false_op = ("gte", "lt") if factor > 0 else ("lte", "gt")
        true_cases.append(_and(guard, {"range": {field: {true_op: boundary}}}))
        false_cases.append(_and(guard, {"range": {field: {false_op: boundary}}}))
    return _Truth(_or(*true_cases), _or(*false_cases))


def _predicate(expr: Predicate, target: str, configuration: Configuration) -> _Truth:
    if not _references_target(expr, target):
        result = evaluate(expr, configuration)
        if result is MISSING:
            return _Truth(NONE, NONE)
        return _Truth(ALL, NONE) if result is True else _Truth(NONE, ALL)

    if isinstance(expr, Equal):
        left_target = _references_target(expr.left, target)
        right_target = _references_target(expr.right, target)
        if left_target == right_target:
            raise TypeError("Equality needs exactly one target field")
        field = _field(expr.left if left_target else expr.right, target)
        value = _value(expr.right if left_target else expr.left, target, configuration)
        if value is MISSING or value is None:
            return _Truth(NONE, NONE)
        term = {"term": {field: value}}
        return _Truth(term, _and(_exists(field), _not(term)))

    if isinstance(expr, Contains):
        left_target = _references_target(expr.left, target)
        right_target = _references_target(expr.right, target)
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
        return _Truth(_and(*(part.true for part in parts)), _or(*(part.false for part in parts)))
    if isinstance(expr, Or):
        parts = [_predicate(part, target, configuration) for part in expr.predicates]
        return _Truth(_or(*(part.true for part in parts)), _and(*(part.false for part in parts)))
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
        if _references_target(rule.expression, target)
    )


__all__ = ["compile_es_conditions"]
