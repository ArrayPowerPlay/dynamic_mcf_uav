"""Tests for the tuning/sensitivity/test split of networks (configs/network_split.yaml, D10, D31)."""
import pytest

from src.core.utils import load_config
from src.experiments.instances import list_instances, split_instance_names


@pytest.mark.parametrize("dataset", ["sndlib", "topology_zoo"])
def test_splits_are_disjoint_and_exclude_scalability_networks(dataset):
    """Tuning, sensitivity and test never overlap; excluded networks (brain) are in none; together they cover everything."""
    tuning, sens, test = (split_instance_names(dataset, s) for s in ("tuning", "sensitivity", "test"))
    excluded = set((load_config("configs/network_split.yaml").get("excluded") or {}).get(dataset, []))
    assert tuning and sens and test
    assert not set(tuning) & set(sens) and not set(tuning) & set(test) and not set(sens) & set(test)
    assert not (set(tuning) | set(sens) | set(test)) & excluded
    assert set(tuning) | set(sens) | set(test) | excluded == set(list_instances(dataset))


def test_split_sizes_match_decision_d31():
    """D31: 11 tuning (4 SNDlib + 7 Zoo), 11 sensitivity (4 SNDlib + 7 Zoo), 68 test (17 SNDlib + 51 Zoo) networks."""
    sizes = {s: (len(split_instance_names("sndlib", s)), len(split_instance_names("topology_zoo", s)))
             for s in ("tuning", "sensitivity", "test")}
    assert sizes == {"tuning": (4, 7), "sensitivity": (4, 7), "test": (17, 51)}


def test_unknown_split_rejected():
    """Only the names in SPLITS are valid split names."""
    with pytest.raises(ValueError):
        split_instance_names("sndlib", "val")


@pytest.mark.parametrize("dataset", ["sndlib", "topology_zoo"])
def test_stored_scenarios_sit_under_their_split_folder(dataset):
    """Every stored scenario folder data/scenarios/rho0.4/<split>/<dataset>/<instance> matches split_of, and none is stray."""
    from src.core.split import SPLITS
    from src.core.utils import ROOT
    from src.experiments.instances import scalability_names
    scal = load_config("configs/scalability.yaml")
    levels = set(scalability_names(scal)) if scal["dataset"] == dataset else set()  # brain@K1000 ... live in `excluded`
    found = {s: {p.name for p in (ROOT / "data/scenarios/rho0.4" / s / dataset).glob("*")} for s in SPLITS}
    for split, names in found.items():
        allowed = set(split_instance_names(dataset, split)) | (levels if split == "excluded" else set())
        assert names == allowed or not names
    assert not (ROOT / "data/scenarios/rho0.4" / dataset).exists()
