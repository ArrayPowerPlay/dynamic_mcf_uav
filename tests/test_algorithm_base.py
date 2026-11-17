"""Tests for the Algorithm base class and registry (src/algorithms/base.py) with a throw-away subclass."""
import pytest

from src.algorithms.base import available_algorithms, get_algorithm, register
from src.core.candidates import build_candidates
from src.core.evaluate import default_params
from src.core.utils import load_config
from src.experiments.run import build_scenario_instance
from tests.dummy_algo import _Cheapest


def _instance():
    net, dem = build_scenario_instance("sndlib", "abilene", load_config("configs/uav.yaml"), 0)
    return net, dem, default_params(net, dem, factor=10.0)


def test_solve_fills_result_and_registry():
    """solve() times the call, counts the score() call, records a trace and excludes candidate time."""
    net, dem, params = _instance()
    assert "_test_cheapest" in available_algorithms()
    res = get_algorithm("_test_cheapest", seed=1).solve(net, dem, None, 1.0, params)
    assert res.n_evals == 1 and len(res.trace) == 1 and res.status == "done"
    assert res.runtime >= 0 and res.meta["cand_time"] > 0 and res.meta["n_candidates"] > 0


def test_params_required_and_unknown_name():
    """Missing params and unknown names fail loudly; duplicate registration is rejected."""
    net, dem, _ = _instance()
    with pytest.raises(ValueError):
        get_algorithm("_test_cheapest").solve(net, dem)
    with pytest.raises(KeyError):
        get_algorithm("nope")
    with pytest.raises(ValueError):
        register("_test_cheapest")(_Cheapest)


def test_partial_candidates_rejected():
    """A subset candidate set is refused unless the algorithm opts in."""
    net, dem, params = _instance()
    part = build_candidates(net, dem, subset=[0])
    with pytest.raises(ValueError):
        get_algorithm("_test_cheapest").solve(net, dem, None, 1.0, params, part)
