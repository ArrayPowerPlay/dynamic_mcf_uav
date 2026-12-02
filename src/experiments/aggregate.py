"""Results aggregator: read every scenario CSV of an experiment, check coverage, turn rows into per-event metrics.

Reads results/<experiment>/<run>/[<variant>/]<dataset>/<instance>/<severity>_seed<N>.csv over all runs of the
experiment (DATA_LAYOUT.md B.5: "gộp ... đọc mọi CSV dưới results/<thí nghiệm>/*/"), so the runs of the five machines
merge into one table. A run is a folder with run_meta.yaml; trace files and summary/ folders are skipped.

Unit of a result: (algorithm, variant, dataset, instance, severity, seed), one row per event. Coverage problems:
  - duplicate:  the same unit in more than one CSV (e.g. two machines ran the same seed); the earliest run is kept;
  - superseded: a unit of a rerun algorithm (`Rerun`, configs/stats.yaml `rerun`) found both in a run made before
                its fix and in one made after it; the run after the fix is kept, the older rows are dropped;
  - old_code:   a unit of a rerun algorithm found only in runs made before the fix; those rows are kept;
  - replaced:   a scenario CSV listed as bad in configs/stats.yaml (`replaced`, e.g. the machine slept during a
                solve); its rows are not read, so the rerun of that scenario is the only copy left;
  - missing:    an expected scenario without rows for an algorithm;
  - incomplete: fewer or more rows than the scenario has events;
  - extra:      rows of a scenario outside the expected set (other split, seed or severity).
Expected scenarios = the scenario files of the split (data/scenarios/rho<ρ>/<split>/...) for the given seeds and
severities; scenarios with 0 events have no rows and are not expected.

Per-event metrics follow docs/evaluation/EVAL_METHODS.md:
  gap         = 100 * ((objective - lam * churn) / lp_bound - 1)   (section 1: Gap never includes the churn penalty)
  churn_rate  = 100 * churn / n_flows                                (section 3)
  ffr         = 100 if n_invalid = 0, overload = 0 and n_dropped = 0 else 0  (section 4, full feasibility)
  fr          = 100 if `feasible` (no invalid path, no overload; drops allowed) else 0
  dropped_vol = 100 * (volume of dropped demands) / (total demand volume)   (section 4); the volume is backed out
                of the row: (objective - cost - lam*churn - overload_penalty*overload) / drop_penalty, because
                evaluate() adds drop_penalty * (dropped + invalid volume) to the objective (core/evaluate.py);
                the penalties sit in the scenario file, the total volume in the rebuilt instance (VolumeInfo)
  dropped_flows = 100 * n_dropped / n_flows (share of flows dropped, counted not weighted)
  t_feas_cap  = t_feas, or T_max when t_feas is empty (NR) or above T_max (STATISTICAL_TESTING_PLAN.md section 1)
  reached     = 100 if t_feas <= T_max else 0; t_1pct and reached_1pct likewise (anytime algorithms only)
Averages of 0/100 indicators are percentages.
"""
from __future__ import annotations

import csv
import json
import math
import subprocess
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from ..core.utils import load_config
from ..events.store import scenario_path
from .instances import split_instance_names

UNIT = ("algorithm", "variant", "dataset", "instance", "severity", "seed")
SCENARIO = ("dataset", "instance", "severity", "seed")
METRICS = ("gap", "churn_rate", "ffr", "fr", "dropped_vol", "dropped_flows", "t_feas_cap", "reached", "runtime", "t_1pct", "reached_1pct")
OVERLOAD_TOL = 1e-9  # overload at or below this counts as 0 (floating point sums of loads)


ROOT = Path(__file__).resolve().parents[2]


def git_is_ancestor(ancestor: str, commit: str, repo: Path = ROOT) -> bool:
    """True if `ancestor` is `commit` or one of its ancestors in `repo` (git merge-base --is-ancestor).

    Raises when git cannot tell (a commit missing from the local repository, or a shallow clone: run `git fetch`).
    """
    out = subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, commit], cwd=repo, capture_output=True,
                         text=True, check=False)
    if out.returncode not in (0, 1):
        raise ValueError(f"git cannot compare commits {ancestor} and {commit!r} ({out.stderr.strip()}); "
                         "run `git fetch` so every run's commit is in the local repository")
    return out.returncode == 0


@dataclass
class Rerun:
    """Algorithms whose results made before commit `fixed_in` are replaced by a rerun (configs/stats.yaml `rerun`).

    A run counts as made after the fix when `fixed_in` is an ancestor of the git_commit of its run_meta.yaml
    ('-dirty' stripped). Example: I31 (DECISION_LOG.md section 65), milp and milp_old before HiGHS ran on 1 thread.
    """
    algorithms: frozenset[str]
    fixed_in: str
    is_ancestor: Callable[[str, str], bool] = git_is_ancestor
    _cache: dict[str, bool] = field(default_factory=dict, repr=False)

    @classmethod
    def from_config(cls, cfg: dict | None) -> Rerun | None:
        """`rerun: {algorithms: [...], fixed_in: <commit>}` of configs/stats.yaml, or None when absent."""
        return cls(frozenset(cfg["algorithms"]), str(cfg["fixed_in"])) if cfg else None

    def after_fix(self, run_dir: Path) -> bool:
        """Whether the run's code contains the fix; a run without a git commit raises (it cannot be placed)."""
        with (run_dir / "run_meta.yaml").open() as f:
            commit = str((yaml.safe_load(f) or {}).get("git_commit") or "").removesuffix("-dirty")
        if not commit:
            raise ValueError(f"{run_dir.name}: run_meta.yaml has no git_commit, cannot tell if it predates "
                             f"{self.fixed_in[:8]}")
        if commit not in self._cache:
            self._cache[commit] = self.is_ancestor(self.fixed_in, commit)
        return self._cache[commit]


@dataclass
class Results:
    """Rows of every kept unit plus the coverage findings of the load."""
    rows: list[dict[str, Any]]
    files: dict[tuple, list[Path]]                       # unit -> every CSV that has it (kept one first)
    time_limit: dict[str, float]                         # run name -> time_limit of its run_meta.yaml
    problems: list[dict[str, Any]] = field(default_factory=list)
    superseded: dict[tuple, list[Path]] = field(default_factory=dict)  # unit -> CSVs dropped for a rerun

    @property
    def duplicates(self) -> dict[tuple, list[Path]]:
        """Units kept from one CSV while another CSV of the same standing has them too."""
        return {u: fs for u, fs in self.files.items() if len(fs) - len(self.superseded.get(u, [])) > 1}


def _run_key(run_dir: Path) -> tuple[str, str]:
    """Sort runs by their timestamp suffix (<name>_YYYYmmdd_HHMMSS), then by name: earliest run first."""
    parts = run_dir.name.rsplit("_", 2)
    return ("_".join(parts[-2:]) if len(parts) == 3 else "", run_dir.name)


def find_runs(exp_dir: Path, names: Iterable[str] | None = None) -> list[Path]:
    """Run folders (those with run_meta.yaml) under results/<experiment>/, earliest first; `names` picks some."""
    if names:
        runs = [exp_dir / n for n in names]
        bad = [str(r) for r in runs if not (r / "run_meta.yaml").is_file()]
        if bad:
            raise FileNotFoundError(f"not a run folder (no run_meta.yaml): {bad}")
    else:
        runs = [p for p in exp_dir.iterdir() if (p / "run_meta.yaml").is_file()]
    return sorted(runs, key=_run_key)


def scenario_csvs(run_dir: Path) -> list[Path]:
    """Main CSV of every scenario in a run (no *_trace.csv, nothing under summary/)."""
    return sorted(p for p in run_dir.rglob("*.csv")
                  if not p.name.endswith("_trace.csv") and "summary" not in p.relative_to(run_dir).parts)


def run_time_limit(run_dir: Path) -> float:
    """time_limit of a run (experiments_config in run_meta.yaml): T_max of t_feas_cap."""
    with (run_dir / "run_meta.yaml").open() as f:
        meta = yaml.safe_load(f)
    return float(meta["experiments_config"]["time_limit"])


def unit_of(row: dict[str, Any]) -> tuple:
    """(algorithm, variant, dataset, instance, severity, seed) of a CSV row."""
    return (row["algorithm"], row.get("variant") or "", row["dataset"], row["instance"], row["severity"],
            int(row["seed"]))


def load_results(exp_dir: Path, runs: Iterable[str] | None = None, rerun: Rerun | None = None,
                 replaced: Iterable[str] = ()) -> Results:
    """Every row of every run of an experiment; a unit found in several CSVs keeps only one of them.

    Kept: the earliest run, except for an algorithm of `rerun`, where a run made after the fix wins over any run
    made before it (the older CSVs are `superseded`, not `duplicate`); a rerun unit with no run after the fix keeps
    its old rows and is reported as `old_code`.

    `replaced` lists scenario CSVs (paths relative to `exp_dir`) that are skipped whole, whatever other copies
    exist; each one skipped is reported as `replaced`. An entry whose run folder is among the loaded runs but whose
    file is not there raises (a typo would silently keep the bad rows); entries of other runs are ignored.
    """
    run_dirs = find_runs(exp_dir, runs)
    loaded = {r.name for r in run_dirs}
    skip = {exp_dir / rel for rel in replaced if Path(rel).parts[0] in loaded}
    unknown = sorted(str(p) for p in skip if not p.is_file())
    if unknown:
        raise FileNotFoundError(f"`replaced` lists CSVs that do not exist: {unknown}")
    skipped: list[dict[str, Any]] = []
    found: dict[tuple, list[tuple[bool, Path, list[dict]]]] = defaultdict(list)   # unit -> (after fix, CSV, rows)
    limits: dict[str, float] = {}
    for run_dir in run_dirs:
        limits[run_dir.name] = run_time_limit(run_dir)
        fixed = rerun.after_fix(run_dir) if rerun else True
        for path in scenario_csvs(run_dir):
            with path.open(newline="") as fh:
                by_unit: dict[tuple, list[dict]] = defaultdict(list)
                for r in csv.DictReader(fh):
                    r["run"] = run_dir.name
                    by_unit[unit_of(r)].append(r)
            if path in skip:
                skipped += [{"problem": "replaced", **dict(zip(UNIT, u)), "detail": f"skipped {path}"}
                            for u in by_unit]
                continue
            for u, rs in by_unit.items():
                found[u].append((fixed, path, rs))
    rows: list[dict[str, Any]] = []
    files: dict[tuple, list[Path]] = {}
    superseded: dict[tuple, list[Path]] = {}
    problems: list[dict[str, Any]] = []
    for u, cands in found.items():
        if rerun and u[0] in rerun.algorithms:
            cands = sorted(cands, key=lambda c: not c[0])   # stable: after the fix first, then earliest run
            if cands[0][0]:
                old = [p for fixed, p, _ in cands if not fixed]
                if old:
                    superseded[u] = old
                    problems.append({"problem": "superseded", **dict(zip(UNIT, u)),
                                     "detail": f"kept {cands[0][1]} | dropped " + " | ".join(map(str, old))})
            else:
                problems.append({"problem": "old_code", **dict(zip(UNIT, u)),
                                 "detail": f"only runs before {rerun.fixed_in[:8]}: " +
                                           " | ".join(str(p) for _, p, _ in cands)})
        rows += cands[0][2]
        files[u] = [p for _, p, _ in cands]
    res = Results(rows, files, limits, superseded=superseded)
    res.problems += [{"problem": "duplicate", **dict(zip(UNIT, u)), "detail": " | ".join(map(str, fs))}
                     for u, fs in res.duplicates.items()] + problems + skipped
    return res


def expected_scenarios(split: str, rho: float, severities: Iterable[str], seeds: Iterable[int], ev_cfg: dict,
                       datasets: Iterable[str] = ("sndlib", "topology_zoo")) -> dict[tuple, int]:
    """{(dataset, instance, severity, seed): number of events} of every scenario file of the split.

    A missing scenario file raises: the scenario set must exist before results can be checked against it.
    """
    out: dict[tuple, int] = {}
    for ds in datasets:
        for inst in split_instance_names(ds, split):
            for sev in severities:
                for seed in seeds:
                    path = scenario_path(ev_cfg, ds, inst, sev, seed, rho)
                    out[(ds, inst, sev, int(seed))] = len(json.loads(path.read_text())["events"])
    return out


def check_coverage(rows: list[dict[str, Any]], expected: dict[tuple, int], algorithms: Iterable[str],
                   variant: str = "") -> list[dict[str, Any]]:
    """Missing, incomplete and extra scenarios of each algorithm (one variant) against `expected`."""
    counts: dict[tuple, int] = defaultdict(int)
    for r in rows:
        if (r.get("variant") or "") == variant:
            counts[(r["algorithm"], *(r[k] for k in SCENARIO[:3]), int(r["seed"]))] += 1
    problems = []
    for a in algorithms:
        for sc, n_events in sorted(expected.items()):
            n = counts.get((a, *sc), 0)
            if n_events and n == 0:
                problems.append({"problem": "missing", **dict(zip(UNIT, (a, variant, *sc))), "detail": ""})
            elif n != n_events:
                problems.append({"problem": "incomplete", **dict(zip(UNIT, (a, variant, *sc))),
                                 "detail": f"{n} rows, {n_events} events"})
    for (a, *sc), _ in sorted(counts.items()):
        if a in algorithms and tuple(sc) not in expected:
            problems.append({"problem": "extra", **dict(zip(UNIT, (a, variant, *sc))), "detail": "not expected"})
    return problems


class VolumeInfo:
    """Penalty weights and total demand volume of a scenario, needed to back out dropped volume from a CSV row.

    The weights (drop_penalty, overload_penalty) are stored in the scenario file; the total volume is the sum of
    d_k of the instance rebuilt exactly as the runner does. Everything is cached, and a scenario or instance is
    only read when a row actually drops a flow.
    """

    def __init__(self, ev_cfg: dict, uav_cfg: dict, default_rho: float):
        self.ev_cfg, self.uav_cfg, self.default_rho = ev_cfg, uav_cfg, default_rho
        self._scenarios: dict[tuple, tuple[float, float, int]] = {}
        self._totals: dict[tuple, float] = {}

    def rho_of(self, row: dict[str, Any]) -> float:
        """Load level rho of a row: the variant's own value in sensitivity runs, else the default."""
        vp = row.get("variant_params")
        return float(json.loads(vp).get("rho", self.default_rho)) if vp else self.default_rho

    def __call__(self, row: dict[str, Any]) -> tuple[float, float, float]:
        """(drop_penalty, overload_penalty, total demand volume) of the scenario of `row`."""
        rho = self.rho_of(row)
        sc_key = (row["dataset"], row["instance"], row["severity"], int(row["seed"]), rho)
        if sc_key not in self._scenarios:
            doc = json.loads(scenario_path(self.ev_cfg, *sc_key).read_text())
            self._scenarios[sc_key] = (doc["drop_penalty"], doc["overload_penalty"], doc["meta"]["instance_seed"])
        drop_pen, over_pen, instance_seed = self._scenarios[sc_key]
        tot_key = (row["dataset"], row["instance"], rho)
        if tot_key not in self._totals:
            from .run import (
                build_scenario_instance,  # heavy import (algorithms, datasets): only when needed
            )
            _, demands = build_scenario_instance(row["dataset"], row["instance"], {**self.uav_cfg, "rho": rho},
                                                 instance_seed)
            self._totals[tot_key] = float(sum(d.value for d in demands))
        return drop_pen, over_pen, self._totals[tot_key]

    @classmethod
    def from_configs(cls, default_rho: float) -> VolumeInfo:
        """VolumeInfo with configs/events.yaml and configs/uav.yaml."""
        return cls(load_config("configs/events.yaml"), load_config("configs/uav.yaml"), default_rho)


def _num(v: str) -> float:
    """CSV cell to float; empty cell (NR) -> nan."""
    return float(v) if v not in ("", None) else math.nan


def dropped_volume_share(row: dict[str, Any], volume: Callable[[dict], tuple[float, float, float]] | None) -> float:
    """Dropped demand volume of a row as a percentage of the total volume (module docstring).

    Rows that drop and invalidate nothing give 0 without reading anything; otherwise `volume(row)` supplies
    (drop_penalty, overload_penalty, total volume). Without `volume` such a row gives nan (flagged by bad_volumes).
    Invalid paths count as dropped, exactly as evaluate() penalises them. Rounding noise below zero is cut to 0.
    """
    if int(row["n_dropped"]) == 0 and int(row["n_invalid"]) == 0:
        return 0.0
    if volume is None:
        return math.nan
    drop_pen, over_pen, total = volume(row)
    vol = (_num(row["objective"]) - _num(row["cost"]) - _num(row["lam"]) * _num(row["churn"])
           - over_pen * _num(row["overload"])) / drop_pen
    return 100 * max(vol, 0.0) / total


def event_metrics(row: dict[str, Any], t_max: float, anytime: bool,
                  volume: Callable[[dict], tuple[float, float, float]] | None = None) -> dict[str, float]:
    """Per-event metrics of one CSV row (module docstring). `anytime` = report t_1pct (EVAL_METHODS.md section 2)."""
    lp, obj = _num(row["lp_bound"]), _num(row["objective"])
    churn, lam, n_flows = _num(row["churn"]), _num(row["lam"]), _num(row["n_flows"])
    n_dropped = int(row["n_dropped"])
    full = int(row["n_invalid"]) == 0 and _num(row["overload"]) <= OVERLOAD_TOL and n_dropped == 0
    t_feas, t_1pct = _num(row["t_feas"]), _num(row["t_1pct"])
    reached = not math.isnan(t_feas) and t_feas <= t_max
    reached_1 = not math.isnan(t_1pct) and t_1pct <= t_max
    return {
        "gap": 100 * ((obj - lam * churn) / lp - 1) if lp > 0 else math.nan,
        "churn_rate": 100 * churn / n_flows if n_flows else math.nan,
        "ffr": 100.0 * full,
        "fr": 100.0 * (str(row["feasible"]) == "True"),
        "dropped_vol": dropped_volume_share(row, volume),
        "dropped_flows": 100 * n_dropped / n_flows if n_flows else math.nan,
        "t_feas_cap": t_feas if reached else t_max,
        "reached": 100.0 * reached,
        "runtime": _num(row["runtime"]),
        "t_1pct": (t_1pct if reached_1 else math.nan) if anytime else math.nan,
        "reached_1pct": 100.0 * reached_1 if anytime else math.nan,
    }


def with_metrics(res: Results, anytime: Iterable[str], volume: VolumeInfo | None = None) -> list[dict[str, Any]]:
    """Rows of `res` with the per-event metrics added (T_max = time_limit of the row's run)."""
    anytime = set(anytime)
    return [{**r, **event_metrics(r, res.time_limit[r["run"]], r["algorithm"] in anytime, volume)}
            for r in res.rows]


def bad_gaps(rows: list[dict[str, Any]], tol: float = 1e-6) -> list[dict[str, Any]]:
    """Rows whose Gap is not finite (LP bound not positive) or below -tol %: must be investigated, never clipped."""
    return [{"problem": "bad_gap", **{k: r[k] for k in UNIT}, "detail": f"t={r['t']} gap={r['gap']!r}"}
            for r in rows if not math.isfinite(r["gap"]) or r["gap"] < -tol]


def bad_volumes(rows: list[dict[str, Any]], tol: float = 1e-6) -> list[dict[str, Any]]:
    """Rows whose dropped volume is missing (nan) or above 100% of the total: the back-out failed, investigate."""
    return [{"problem": "bad_volume", **{k: r[k] for k in UNIT}, "detail": f"t={r['t']} dropped_vol={r['dropped_vol']!r}"}
            for r in rows if not math.isfinite(r["dropped_vol"]) or r["dropped_vol"] > 100 + tol]


def scenario_means(rows: list[dict[str, Any]], metrics: Iterable[str] = METRICS) -> dict[tuple, dict[str, float]]:
    """{unit: {metric: mean over the events of that scenario}} (EVAL_METHODS.md section 0: events first)."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[unit_of(r)].append(r)
    out = {}
    for u, rs in groups.items():
        out[u] = {m: _nanmean([r[m] for r in rs]) for m in metrics}
        out[u]["n_events"] = len(rs)
        out[u]["variant_params"] = rs[0].get("variant_params") or ""
    return out


def _nanmean(values: list[float]) -> float:
    """Mean ignoring nan; nan if nothing is left."""
    v = [x for x in values if not math.isnan(x)]
    return float(np.mean(v)) if v else math.nan


def block_table(means: dict[tuple, dict[str, float]], algorithms: list[str], metric: str, variant: str = ""
                ) -> tuple[list[tuple[str, str]], np.ndarray, list[dict[str, Any]]]:
    """Y[b, a] of one metric (STATISTICAL_TESTING_PLAN.md section 2): block = network (dataset, instance).

    Per block, only the scenarios that every algorithm has are used (paired data); seeds are averaged per severity,
    then severities with equal weight. Returns (blocks, Y with one row per block, dropped blocks with the reason).
    With full coverage (check_coverage empty) nothing is dropped and every scenario is used.
    """
    by_block: dict[tuple, dict[str, dict[tuple, float]]] = defaultdict(lambda: defaultdict(dict))
    for (a, v, ds, inst, sev, seed), m in means.items():
        if v == variant and a in algorithms:
            by_block[(ds, inst)][a][(sev, seed)] = m[metric]
    blocks, rows, dropped = [], [], []
    for b in sorted(by_block):
        per_alg = by_block[b]
        common = set.intersection(*(set(per_alg.get(a, {})) for a in algorithms))
        common = {s for s in common if all(not math.isnan(per_alg[a][s]) for a in algorithms)}
        if not common:
            dropped.append({"dataset": b[0], "instance": b[1], "reason": "no scenario shared by every algorithm"})
            continue
        sevs = sorted({sev for sev, _ in common})
        rows.append([np.mean([np.mean([per_alg[a][s] for s in common if s[0] == sev]) for sev in sevs])
                     for a in algorithms])
        blocks.append(b)
    return blocks, np.array(rows, dtype=float).reshape(len(blocks), len(algorithms)), dropped
