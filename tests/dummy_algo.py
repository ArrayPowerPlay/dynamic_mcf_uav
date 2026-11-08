"""Throw-away algorithm used by the base-class and runner tests (registers '_test_cheapest')."""
from src.algorithms.base import Algorithm, register
from src.core.network import Solution


@register("_test_cheapest")
class _Cheapest(Algorithm):
    """Test algorithm: every demand takes its cheapest candidate (ignores capacity)."""

    def _solve(self, network, demands, old_solution, time_limit, params, candidates):
        sol = Solution(tuple(p[0] if p else None for p in candidates.paths))
        self.score(sol)
        return sol
