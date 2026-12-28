"""Metrics registry: every metric has an explicit formula definition."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.money import money


@dataclass
class MetricDefinition:
    name: str
    formula: str
    inputs: list = field(default_factory=list)   # required keys
    unit: str = ""


class MetricsRegistry:
    def __init__(self):
        self.definitions: dict[str, MetricDefinition] = {}

    def define(self, definition: MetricDefinition) -> MetricDefinition:
        self.definitions[definition.name] = definition
        return definition

    def get(self, name: str) -> MetricDefinition:
        from ..core.errors import NotFoundError
        definition = self.definitions.get(name)
        if definition is None:
            raise NotFoundError(f"Metric not defined: {name}")
        return definition

    def compute(self, name: str, values: dict, fn) -> Decimal:
        definition = self.get(name)
        missing = [k for k in definition.inputs if values.get(k) is None]
        if missing:
            from ..core.errors import NeedsVerificationError
            raise NeedsVerificationError(f"Metric {name} missing inputs: {missing}",
                                         "مدخلات ناقصة لحساب المؤشر")
        return money(fn(values))
