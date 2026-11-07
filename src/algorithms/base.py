"""Common result type of every algorithm.

All algorithms expose solve(network, demands, old_solution, time_limit, params, ...) -> SolveResult.
`runtime` excludes building the candidate set (D24; see `meta["cand_time"]`). `trace` is the anytime record: one TracePoint each time
the best-so-far solution improved (used to read T_feas); algorithms with no anytime information leave it empty.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..core.candidates import CandidateSet
from ..core.network import Solution


def require_full(candidates: CandidateSet | None, n_demands: int) -> None:
    """Reject a partial candidate set in an algorithm that may route any demand."""
    if candidates is not None and not candidates.covers(range(n_demands)):
        raise ValueError("a partial candidate set (built for a subset) cannot be used here")


@dataclass(frozen=True)
class TracePoint:
    """Best-so-far solution at time `t` seconds after solve() started."""

    t: float
    objective: float
    feasible: bool
    n_dropped: int


@dataclass(frozen=True)
class SolveResult:
    """Outcome of one solve() call."""

    solution: Solution
    runtime: float  # seconds, candidate set build time excluded (D24)
    status: str  # algorithm-specific: "done", "optimal", "time_limit", "max_evals", ...
    trace: tuple[TracePoint, ...] = ()
    n_evals: int = 0  # fitness (evaluate) calls made by the search
    meta: dict[str, Any] = field(default_factory=dict)
