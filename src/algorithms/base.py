"""Abstract base class every routing algorithm (baseline or proposed) inherits from.

To add an algorithm: create src/algorithms/<file>.py with a subclass decorated by @register("<name>") that
implements `_solve`, optionally put its parameters in configs/<name>.yaml, and list <name> in
configs/experiments.yaml. Modules in this package are auto-imported, so nothing else needs editing.

The public entry point is `Algorithm.solve(network, demands, old_solution, time_limit, params, candidates)`
-> SolveResult. It is shared by all algorithms and handles the common work, so results are comparable:
- builds the candidate set if none is passed: with the old solution's path added only when the subclass sets
  `uses_old_solution = True` (warm-start algorithms); from-scratch algorithms get the set without old paths (D32);
  its build time is never counted in `runtime` (D24);
- rejects a partial candidate set unless the subclass sets `needs_full_candidates = False`;
- times `_solve` (`runtime`), counts fitness calls (`n_evals`) and records the anytime `trace`.
`trace` holds one TracePoint each time the best-so-far solution improved (used to read T_feas).
All scoring goes through the one shared core.evaluate.evaluate.
"""
from __future__ import annotations

import importlib
import pkgutil
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

from ..core.candidates import CandidateSet, build_candidates
from ..core.evaluate import EvalParams, EvalResult, evaluate
from ..core.network import Demand, Network, Solution
from ..core.utils import ROOT, load_config, make_rng


def require_full(candidates: CandidateSet | None, n_demands: int) -> None:
    """Reject a partial candidate set in an algorithm that may route any demand."""
    if candidates is not None and not candidates.covers(range(n_demands)):
        raise ValueError("a partial candidate set (built for a subset) cannot be used here")


@dataclass(frozen=True)
class TracePoint:
    """Best-so-far solution at time `t` seconds after `_solve` started."""

    t: float
    objective: float
    feasible: bool
    n_dropped: int


@dataclass(frozen=True)
class SolveResult:
    """Outcome of one solve() call."""

    solution: Solution
    runtime: float  # seconds, candidate set build time excluded (D24)
    status: str  # algorithm-specific: "done", "optimal", "time_limit", ...
    trace: tuple[TracePoint, ...] = ()
    n_evals: int = 0  # fitness (evaluate) calls made by the search through `score`
    meta: dict[str, Any] = field(default_factory=dict)


class Algorithm(ABC):
    """Base class of all algorithms; subclasses implement `_solve` only.

    Attributes set by the subclass:
        name: registry key (set by @register); also the name of configs/<name>.yaml.
        needs_full_candidates: False if the algorithm only routes some demands and accepts a partial set.
        uses_old_solution: True for warm-start algorithms (B2, B4, B5, WIR-GA): their candidate set also holds
            the old path of each demand. False (default) for from-scratch algorithms (B1, MILP, B3): they get
            the set without old paths and never see the old solution (D32).
    Attributes available inside `_solve`:
        self.seed, self.config (parameters), self.rng (seeded numpy Generator),
        self.status / self.meta (optional; copied into the SolveResult), self.score(solution).
    """

    name: ClassVar[str] = ""
    needs_full_candidates: ClassVar[bool] = True
    uses_old_solution: ClassVar[bool] = False

    def __init__(self, seed: int = 0, config: dict[str, Any] | None = None) -> None:
        """Store the seed and parameters (default: configs/<name>.yaml if that file exists)."""
        self.seed = seed
        self.config = self.default_config() if config is None else config
        self.rng = make_rng(seed, 4)  # stream 4 = algorithms
        self._reset()

    @classmethod
    def default_config(cls) -> dict[str, Any]:
        """Parameters from configs/<name>.yaml, or {} when the algorithm has no config file."""
        path = ROOT / "configs" / f"{cls.name}.yaml"
        return load_config(path) if path.exists() else {}

    def _reset(self) -> None:
        """Clear the per-call state."""
        self.status = "done"
        self.meta: dict[str, Any] = {}
        self._trace: list[TracePoint] = []
        self._n_evals = 0
        self._best = float("inf")
        self._t0 = time.perf_counter()
        self._ctx: tuple | None = None

    @abstractmethod
    def _solve(self, network: Network, demands: list[Demand], old_solution: Solution | None,
               time_limit: float | None, params: EvalParams, candidates: CandidateSet) -> Solution:
        """Return a solution for `network`. Pick paths from `candidates`; call `self.score` to evaluate."""

    def score(self, solution: Solution) -> EvalResult:
        """Evaluate `solution` (one counted fitness call) and record a trace point if it is the best so far."""
        network, demands, old, params = self._ctx
        res = evaluate(network, demands, solution, old, params)
        self._n_evals += 1
        if res.objective < self._best:
            self._best = res.objective
            self._trace.append(TracePoint(time.perf_counter() - self._t0, res.objective, res.feasible,
                                          res.n_dropped))
        return res

    def solve(self, network: Network, demands: list[Demand], old_solution: Solution | None = None,
              time_limit: float | None = None, params: EvalParams | None = None,
              candidates: CandidateSet | None = None) -> SolveResult:
        """Run the algorithm once. `params` is required: pass the scenario's penalties (fixed on G_0).

        A prebuilt `candidates` set is reused as is; otherwise one is built (from `old_solution` only if
        `uses_old_solution`). Either way
        its build time is reported in meta["cand_time"] and excluded from `runtime`.
        """
        if params is None:
            raise ValueError("params is required (use the scenario's penalties)")
        if self.needs_full_candidates:
            require_full(candidates, len(demands))
        cands = candidates if candidates is not None else build_candidates(
            network, demands, None, old_solution if self.uses_old_solution else None, params=params)
        self._reset()
        self._ctx = (network, demands, old_solution, params)
        self._t0 = time.perf_counter()
        sol = self._solve(network, demands, old_solution, time_limit, params, cands)
        runtime = time.perf_counter() - self._t0
        if not self._trace:  # algorithm never called score(): record its final solution (not timed, not counted)
            res = evaluate(network, demands, sol, old_solution, params)
            self._trace.append(TracePoint(runtime, res.objective, res.feasible, res.n_dropped))
        meta = {"n_candidates": int(cands.counts().sum()), "cand_time": cands.build_time, **self.meta}
        return SolveResult(sol, runtime, self.status, tuple(self._trace), self._n_evals, meta)


_REGISTRY: dict[str, type[Algorithm]] = {}


def register(name: str):
    """Class decorator: make the algorithm available as `name` in configs/experiments.yaml."""
    def deco(cls: type[Algorithm]) -> type[Algorithm]:
        if name in _REGISTRY:
            raise ValueError(f"algorithm name '{name}' is already registered")
        cls.name = name
        _REGISTRY[name] = cls
        return cls
    return deco


def available_algorithms() -> list[str]:
    """Names of all registered algorithms (imports every module of this package first)."""
    for m in pkgutil.iter_modules([str(Path(__file__).parent)]):
        if m.name != "base":
            importlib.import_module(f"{__package__}.{m.name}")
    return sorted(_REGISTRY)


def get_algorithm(name: str, seed: int = 0, config: dict[str, Any] | None = None) -> Algorithm:
    """Create the registered algorithm `name` with the given seed (and optional parameter override)."""
    if name not in available_algorithms():
        raise KeyError(f"unknown algorithm '{name}'; registered: {available_algorithms()}")
    return _REGISTRY[name](seed, config)
