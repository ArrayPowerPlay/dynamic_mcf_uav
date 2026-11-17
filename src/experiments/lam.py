"""The one place that turns the starting solution S_0 into the churn weight lambda (DATA_LAYOUT.md section B.7, I19).

    cbar   = (routing cost of S_0) / (number of demands S_0 routes)
    lambda = lam_mult * cbar

lambda is never stored: it is recomputed from S_0 for each scenario, so a change in how cost is computed can
never leave a stale value behind. The cost comes from the shared evaluate() (path cost only, no penalty);
dropped or invalid demands are left out of the denominator so they do not pull cbar down. S_0 has no old
solution, so it needs no lambda itself and there is no circular dependency.
"""
from __future__ import annotations

from ..core.evaluate import EvalParams, evaluate
from ..core.network import Demand, Network, Solution


def compute_lambda(network: Network, demands: list[Demand], s0: Solution, lam_mult: float) -> tuple[float, float]:
    """Return (lam, cbar) for S_0 on G_0: cbar = mean path cost per routed demand, lam = lam_mult * cbar.

    cbar is 0 when S_0 routes no demand (then lam is 0 whatever lam_mult is).
    """
    if lam_mult < 0:
        raise ValueError("lam_mult must be >= 0")
    res = evaluate(network, demands, s0, None, EvalParams(lam=0.0))
    routed = len(demands) - res.n_dropped - res.n_invalid
    cbar = res.cost / routed if routed > 0 else 0.0
    return lam_mult * cbar, cbar
