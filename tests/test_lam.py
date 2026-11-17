"""Tests for the churn weight lambda = lam_mult * cbar computed from S_0 (src/experiments/lam.py, DATA_LAYOUT B.7)."""
import pytest

from src.core.evaluate import evaluate
from src.core.network import Demand, Solution
from src.experiments.lam import compute_lambda
from tests.test_core import square


def test_cbar_is_mean_path_cost_of_routed_demands_only():
    """Two routed demands (costs 2*2 and 3*3) and one dropped: cbar = 13 / 2, the drop is not in the denominator."""
    net = square()  # sides cost 1, diagonal (edge 4) cost 3
    dem = [Demand("a", 0, 2, 2.0), Demand("b", 0, 2, 3.0), Demand("c", 0, 2, 1.0)]
    s0 = Solution(((0, 1), (4,), None))
    lam, cbar = compute_lambda(net, dem, s0, 2.0)
    assert evaluate(net, dem, s0).cost == pytest.approx(2 * 2 + 3 * 3)
    assert cbar == pytest.approx(13 / 2) and lam == pytest.approx(13.0)


def test_invalid_paths_are_not_counted_as_routed():
    net = square()
    dem = [Demand("a", 0, 2, 2.0), Demand("b", 0, 2, 3.0)]
    s0 = Solution(((0, 1), (2,)))  # (2,) joins 2-3, not 0-2: invalid
    assert compute_lambda(net, dem, s0, 1.0) == pytest.approx((4.0, 4.0))


def test_zero_multiplier_and_nothing_routed():
    net = square()
    dem = [Demand("a", 0, 2, 2.0)]
    assert compute_lambda(net, dem, Solution(((0, 1),)), 0.0) == pytest.approx((0.0, 4.0))
    assert compute_lambda(net, dem, Solution((None,)), 1.0) == (0.0, 0.0)
    with pytest.raises(ValueError):
        compute_lambda(net, dem, Solution(((0, 1),)), -1.0)
