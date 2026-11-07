"""Tests for the tuning/test split of networks (configs/network_split.yaml, D10)."""
import pytest

from src.core.utils import load_config
from src.experiments.instances import list_instances, split_instance_names


@pytest.mark.parametrize("dataset", ["sndlib", "topology_zoo"])
def test_splits_are_disjoint_and_exclude_scalability_networks(dataset):
    """Tuning and test never overlap; excluded networks (brain) are in neither."""
    tuning, test = split_instance_names(dataset, "tuning"), split_instance_names(dataset, "test")
    excluded = set((load_config("configs/network_split.yaml").get("excluded") or {}).get(dataset, []))
    assert tuning and test and not set(tuning) & set(test)
    assert not (set(tuning) | set(test)) & excluded
    assert set(tuning) | set(test) | excluded == set(list_instances(dataset))


def test_split_sizes_match_decision_d10():
    """D10: 12 tuning networks (7 SNDlib + 5 Zoo); 78 test networks (18 SNDlib + 60 Zoo)."""
    assert (len(split_instance_names("sndlib", "tuning")), len(split_instance_names("topology_zoo", "tuning"))) == (7, 5)
    assert (len(split_instance_names("sndlib", "test")), len(split_instance_names("topology_zoo", "test"))) == (18, 60)


def test_unknown_split_rejected():
    """Only 'tuning' and 'test' are valid split names."""
    with pytest.raises(ValueError):
        split_instance_names("sndlib", "val")


@pytest.mark.parametrize("dataset", ["sndlib", "topology_zoo"])
def test_stored_scenarios_sit_under_their_split_folder(dataset):
    """Every stored scenario folder data/scenarios/<split>/<dataset>/<instance> matches split_of, and none is stray."""
    from src.core.split import SPLITS
    from src.core.utils import ROOT
    found = {s: {p.name for p in (ROOT / "data/scenarios" / s / dataset).glob("*")} for s in SPLITS}
    for split, names in found.items():
        assert names == set(split_instance_names(dataset, split)) or not names
    assert not (ROOT / "data/scenarios" / dataset).exists()
