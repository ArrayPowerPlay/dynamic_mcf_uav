"""Shared utilities: config loading, seeded RNG, and the fitness-call budget counter."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(path: str | Path) -> dict[str, Any]:
    """Read a YAML config (relative paths are resolved against the project root)."""
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    with p.open() as f:
        return yaml.safe_load(f)


def make_rng(seed: int, *stream: int) -> np.random.Generator:
    """Independent, reproducible generator for (seed, stream...); never touches global state."""
    return np.random.default_rng(np.random.SeedSequence([seed, *stream]))


class EvalCounter:
    """Wraps an evaluate-like callable and counts calls, so algorithms get equal budgets.

    `budget=None` means unlimited. Once the budget is spent, `exhausted` is True; algorithms
    must stop (the counter itself still evaluates, so no call is silently lost).
    """

    def __init__(self, fn: Callable[..., Any], budget: int | None = None) -> None:
        self._fn = fn
        self.budget = budget
        self.calls = 0

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        self.calls += 1
        return self._fn(*args, **kwargs)

    @property
    def exhausted(self) -> bool:
        return self.budget is not None and self.calls >= self.budget
