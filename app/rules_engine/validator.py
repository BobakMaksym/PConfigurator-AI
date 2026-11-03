"""Validate a configuration using an injected collection of rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from app.rules_engine.domain import Configuration
from app.rules_engine.evaluator import MISSING, evaluate
from app.rules_engine.rule import Rule


@dataclass(frozen=True, slots=True)
class ValidationError:
    rule_code: str
    message: str


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Results for one snapshot of a configuration and a set of rules."""

    errors: tuple[ValidationError, ...]
    pending_rule_codes: tuple[str, ...]
    configuration_id: int | None = None

    @property
    def is_valid(self) -> bool:
        """No evaluated rule failed; pending rules may still exist."""
        return not self.errors


class ConfigurationValidator:
    def __init__(self, rules: Iterable[Rule]) -> None:
        self._rules = list(rules)

    def validate(self, configuration: Configuration) -> ValidationResult:
        errors: list[ValidationError] = []
        pending: list[str] = []

        for rule in self._rules:
            result = evaluate(rule.expression, configuration)
            if result is True:
                continue
            elif result is False:
                errors.append(ValidationError(rule.code, rule.error_message))
            elif result is MISSING:
                pending.append(rule.code)
            else:
                raise TypeError(
                    f"Rule {rule.code!r} must evaluate to True, False, or MISSING"
                )

        return ValidationResult(tuple(errors), tuple(pending), configuration.id)


__all__ = [
    "ValidationError",
    "ValidationResult",
    "ConfigurationValidator",
]
