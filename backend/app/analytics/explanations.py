"""Explainable summaries: narratives cite the exact numbers used."""
from __future__ import annotations


def explain_metric(name: str, value, inputs: dict, note: str = "") -> str:
    parts = ", ".join(f"{k}={v}" for k, v in (inputs or {}).items())
    base = f"{name} = {value} (inputs: {parts})." if parts else f"{name} = {value}."
    return f"{base} {note}".strip()
