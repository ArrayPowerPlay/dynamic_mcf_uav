"""Statistics of an experiment (Sheet week 9 item 7): merge every run, check coverage, tables, tests, figures.

Usage:
  python scripts/analyze_results.py --experiment main --coverage-only            # missing / duplicate scenarios
  python scripts/analyze_results.py --experiment main                            # full analysis, all runs merged
  python scripts/analyze_results.py --experiment main --seeds 16 17 18 19 --algorithms repair milp milp_old \
         ga_scratch --proposed ga_scratch --partial --name trial                # trial on part of the data
  python scripts/analyze_results.py --experiment sensitivity                     # ΔGap per variant (OFAT)
  python scripts/analyze_results.py --experiment static                          # Phase 1 table (I30), LaTeX too
  python scripts/analyze_results.py --experiment ablation                        # WIR-GA variants vs full (I32), LaTeX too
  python scripts/analyze_results.py --experiment scalability                     # T_feas, FFR, path set time per K (I33), LaTeX too

Settings (alpha, permutations, bootstrap, seed, proposed method, baselines, split and seeds of each experiment)
come from configs/stats.yaml. Reads results/<experiment>/*/ (every run folder with run_meta.yaml) or only --runs.

Output (DATA_LAYOUT.md B.5): tables in <run>/summary/ (CSV, plus tables_<ts>.tex: the LaTeX tables of the paper,
marked "Bản tạm" when fewer seeds than planned were used) and figures in figures/<experiment>/<run>/, every file name
suffixed with the analysis timestamp (nothing is overwritten). <run> is the analysed run when --runs names exactly
one, otherwise a new folder results/<experiment>/<name>_<timestamp>/ holding analysis_meta.yaml (the list of
merged runs) and summary/; it has no run_meta.yaml, so later merges skip it.

Coverage problems (missing, incomplete, duplicate, extra, superseded, old_code, replaced, bad Gap, bad dropped volume)
are always written to coverage_<ts>.csv. Reruns (configs/stats.yaml `rerun`): for milp / milp_old a run made after the HiGHS
1-thread fix wins over an older one (`superseded`, not blocking); a unit with only older rows is `old_code`, which
blocks when the experiment sets `rerun_required`. CSVs listed under `replaced` of an experiment are skipped
(`replaced`, not blocking).
Tests need complete data (STATISTICAL_TESTING_PLAN.md section 2): with problems other than 'extra' the script
stops unless --partial, which keeps, per network, only the scenarios every compared algorithm has.
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.utils import load_config
from src.experiments import aggregate as ag
from src.experiments import latex_tables as lt
from src.experiments import plots, report
from src.experiments import scalability_report as scr
from src.experiments import static_report as sr
from src.experiments.ablation import ablation_instances
from src.experiments.instances import split_instance_names
from src.experiments.run import git_commit

BLOCKING = ("missing", "incomplete", "duplicate", "bad_gap", "bad_volume")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--experiment", required=True, choices=["main", "sensitivity", "static", "ablation", "scalability"])
    ap.add_argument("--config", default="configs/ablation.yaml", help="ablation only: config of the analysed runs")
    ap.add_argument("--runs", nargs="*", help="run folder names under results/<experiment>/ (default: all)")
    ap.add_argument("--seeds", nargs="*", type=int, help="expected seeds (default: 0..n_seeds-1 of configs/stats.yaml)")
    ap.add_argument("--severities", nargs="*", help="expected severities (default: configs/stats.yaml)")
    ap.add_argument("--algorithms", nargs="*", help="algorithms to compare (default: proposed + baselines)")
    ap.add_argument("--proposed", help="override the proposed method of configs/stats.yaml")
    ap.add_argument("--partial", action="store_true", help="analyse despite coverage problems (trial runs)")
    ap.add_argument("--coverage-only", action="store_true", help="only check coverage")
    ap.add_argument("--name", default="analysis", help="prefix of the output folder when several runs are merged")
    ap.add_argument("--no-figures", action="store_true")
    return ap.parse_args(argv)


def write_text(path: Path, text: str) -> Path:
    """Write a text file that must not exist yet (results are never overwritten)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        f.write(text)
    return path


def output_dirs(exp_dir: Path, args: argparse.Namespace, stamp: str) -> tuple[Path, Path]:
    """(summary dir, figure dir): the analysed run itself, or a new analysis folder when runs are merged."""
    if args.runs and len(args.runs) == 1:
        run = exp_dir / args.runs[0]
    else:
        run = exp_dir / f"{args.name}_{stamp}"
        run.mkdir(parents=True, exist_ok=False)
        with (run / "analysis_meta.yaml").open("x") as f:
            yaml.safe_dump({"command": " ".join(sys.argv), "git_commit": git_commit(),
                            "runs": sorted(p.name for p in ag.find_runs(exp_dir, args.runs))}, f, sort_keys=False)
    return run / "summary", ROOT / "figures" / exp_dir.name / run.name


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    cfg = load_config("configs/stats.yaml")
    ecfg = cfg["experiments"][args.experiment]
    results_dir = load_config("configs/experiments.yaml")["results_dir"]
    if args.experiment == "ablation":
        results_dir = load_config(args.config).get("results_dir") or results_dir
    exp_dir = ROOT / results_dir / args.experiment
    stamp = time.strftime("%Y%m%d_%H%M%S")
    if not exp_dir.is_dir() or not ag.find_runs(exp_dir, args.runs):
        raise SystemExit(f"no run folder (with run_meta.yaml) under {exp_dir}")
    if args.experiment == "static":
        return static_main(args, ecfg, exp_dir, stamp, cfg["labels"])
    if args.experiment == "ablation":
        return ablation_main(args, cfg, ecfg, exp_dir, stamp)
    if args.experiment == "scalability":
        return scalability_main(args, cfg, ecfg, exp_dir, stamp)
    proposed = args.proposed or cfg["proposed"]
    algorithms = args.algorithms or [proposed, *cfg["baselines"]]
    if proposed not in algorithms:
        raise SystemExit(f"--proposed {proposed} is not in the compared algorithms {algorithms}")
    baselines = [a for a in algorithms if a != proposed]
    seeds = args.seeds if args.seeds is not None else list(range(int(ecfg["n_seeds"])))
    severities = args.severities or ecfg["severities"]

    res = ag.load_results(exp_dir, args.runs, ag.Rerun.from_config(cfg.get("rerun")),
                          ecfg.get("replaced", ()))
    if len(set(res.time_limit.values())) > 1:
        raise SystemExit(f"runs use different time limits {res.time_limit}: T_max of t_feas is ambiguous")
    rows = ag.with_metrics(res, cfg["anytime"], ag.VolumeInfo.from_configs(float(ecfg.get("rho", 0.4))))
    ev_cfg = load_config("configs/events.yaml")
    variants = sorted({r.get("variant") or "" for r in rows})
    in_scope = [r for r in rows if r["algorithm"] in algorithms]
    problems = list(res.problems) + ag.bad_gaps(in_scope) + ag.bad_volumes(in_scope)
    for v in variants:
        rho = float(ecfg.get("rho", 0.4))
        vp = next((r["variant_params"] for r in rows if (r.get("variant") or "") == v and r["variant_params"]), "")
        if vp:
            rho = float(yaml.safe_load(vp).get("rho", rho))
        expected = ag.expected_scenarios(ecfg["split"], rho, severities, seeds, ev_cfg)
        problems += ag.check_coverage(rows, expected, algorithms, v)
    counts = Counter((p["problem"], p["algorithm"]) for p in problems)
    print(f"{len(res.rows)} rows from {len(res.time_limit)} runs; variants {variants or ['-']}")
    for (prob, alg), n in sorted(counts.items()):
        print(f"  {prob:10s} {alg:12s} {n}")
    blocking_kinds = BLOCKING + (("old_code",) if ecfg.get("rerun_required") else ())
    blocking = [p for p in problems if p["problem"] in blocking_kinds]

    summary, fig_dir = output_dirs(exp_dir, args, stamp)
    print("wrote", report.write_table(summary / f"coverage_{stamp}.csv", problems or [{"problem": "none"}]))
    if args.coverage_only:
        return 0
    if blocking and not args.partial:
        print(f"{len(blocking)} blocking coverage problems: fix the runs, or pass --partial for a trial analysis")
        return 1
    rows = [r for r in rows if r["algorithm"] in algorithms and int(r["seed"]) in seeds and r["severity"] in severities]
    means = ag.scenario_means(rows)
    desc, desc_sev = report.descriptive(rows), report.descriptive(rows, ["severity"])
    labels = {a: cfg["labels"].get(a, a) for a in algorithms}
    planned = int(ecfg["n_seeds"])
    used = sorted({int(r["seed"]) for r in rows})            # seeds actually in the tables (caption, "Bản tạm")
    written = [report.write_table(summary / f"descriptive_{stamp}.csv", desc),
               report.write_table(summary / f"descriptive_by_severity_{stamp}.csv", desc_sev),
               report.write_table(summary / f"descriptive_by_event_kind_{stamp}.csv",
                                  report.descriptive(rows, ["event_kind"]))]
    if args.experiment == "main":
        friedman, pairs, blocks, tables = report.tests(means, algorithms, proposed, baselines, cfg)
        written += [report.write_table(summary / f"friedman_{stamp}.csv", friedman),
                    report.write_table(summary / f"pairwise_{stamp}.csv", pairs),
                    report.write_table(summary / f"blocks_{stamp}.csv", blocks)]
        written.append(write_text(summary / f"tables_{stamp}.tex", "\n".join([
            "% Bảng thí nghiệm chính, sinh bởi scripts/analyze_results.py; không sửa tay (chạy lại để cập nhật).",
            lt.descriptive_table(desc, desc_sev, algorithms, labels, used, planned, args.partial),
            lt.pairwise_table(friedman, pairs, proposed, baselines, labels, used, planned, float(cfg["alpha"]),
                              args.partial)])))
        for f in friedman:
            print(f"{f['metric']:11s} Friedman N={f['n_blocks']} chi2={f['statistic']:.2f} p_perm={f['p_perm']:.3g}")
        for p in pairs:
            print(f"  {p['metric']:11s} {proposed} vs {p['baseline']:10s} median d={p['median_d']:+.3f} "
                  f"W/T/L={p['wins']}/{p['ties']}/{p['losses']} p={p['p']:.3g} holm={p['holm_p']:.3g} "
                  f"r={p['rank_biserial']:+.2f}")
        if not args.no_figures:
            for m, (_, y) in tables.items():
                written.append(plots.block_boxplot(fig_dir / f"block_{m}_{stamp}.png", y, algorithms, m))
                written.append(plots.diff_histograms(fig_dir / f"diff_{m}_{stamp}.png", y, algorithms, proposed,
                                                     baselines, m))
    else:
        sens = report.sensitivity(means, ecfg["base_variant"], cfg)
        written.append(report.write_table(summary / f"sensitivity_{stamp}.csv", sens))
        written.append(write_text(summary / f"tables_{stamp}.tex", "\n".join([
            "% Bảng độ nhạy, sinh bởi scripts/analyze_results.py; không sửa tay (chạy lại để cập nhật).",
            lt.sensitivity_table(sens, ecfg["base_variant"], algorithms, labels, used, planned, args.partial)])))
        if not args.no_figures:
            written += plots.sensitivity_plots(fig_dir / stamp, sens, ecfg["base_variant"],
                                               list(report.SENSITIVITY_METRICS))
    for w in written:
        print("wrote", w)
    return 0


def ablation_main(args: argparse.Namespace, cfg: dict, ecfg: dict, exp_dir: Path, stamp: str) -> int:
    """WIR-GA ablation (I32): coverage per variant, descriptive, Friedman and `reference` vs each other variant.

    Only wir_ga rows count; each variant plays the role of an algorithm (report.ablation_rows). Tested metrics, the
    reference variant and the LaTeX labels come from configs/stats.yaml, the variant list from configs/ablation.yaml.
    """
    acfg = load_config(args.config)
    if "results_dir" in acfg:   # a later ablation: its own networks and seeds instead of those of stats.yaml
        ecfg = {**ecfg, "split": acfg["split"], "n_seeds": acfg["n_seeds"], "severities": [acfg["severity"]],
                "replaced": ()}
    variants = list(acfg["variants"])
    reference = ecfg["reference"]
    others = [v for v in variants if v != reference]
    if reference not in variants:
        raise SystemExit(f"reference variant {reference!r} is not in the ablation variants {variants}")
    seeds = args.seeds if args.seeds is not None else list(range(int(ecfg["n_seeds"])))
    severities = args.severities or ecfg["severities"]
    metrics = tuple(ecfg["metrics"])
    res = ag.load_results(exp_dir, args.runs, replaced=ecfg.get("replaced", ()))
    if len(set(res.time_limit.values())) > 1:
        raise SystemExit(f"runs use different time limits {res.time_limit}: T_max of t_feas is ambiguous")
    rows = ag.with_metrics(res, cfg["anytime"], ag.VolumeInfo.from_configs(float(ecfg["rho"])))
    in_scope = [r for r in rows if r["algorithm"] == "wir_ga"]
    problems = list(res.problems) + ag.bad_gaps(in_scope) + ag.bad_volumes(in_scope)
    expected = ag.expected_scenarios(ecfg["split"], float(ecfg["rho"]), severities, seeds, load_config("configs/events.yaml"))
    networks = {(ds, n) for ds, names in ablation_instances(acfg).items() for n in names}
    expected = {k: v for k, v in expected.items() if (k[0], k[1]) in networks}
    for v in variants:
        problems += ag.check_coverage(rows, expected, ["wir_ga"], v)
    problems += [{"problem": "extra", "algorithm": "wir_ga", "variant": v, "dataset": "", "instance": "", "severity": "",
                  "seed": "", "detail": f"variant not in {args.config}"}
                 for v in sorted({r["variant"] for r in in_scope} - set(variants))]
    counts = Counter((p["problem"], p["variant"]) for p in problems)
    print(f"{len(res.rows)} rows from {len(res.time_limit)} runs; variants {variants}")
    for (prob, var), n in sorted(counts.items()):
        print(f"  {prob:10s} {var:12s} {n}")
    blocking = [p for p in problems if p["problem"] in BLOCKING]
    summary, fig_dir = output_dirs(exp_dir, args, stamp)
    print("wrote", report.write_table(summary / f"coverage_{stamp}.csv", problems or [{"problem": "none"}]))
    if args.coverage_only:
        return 0
    if blocking and not args.partial:
        print(f"{len(blocking)} blocking coverage problems: fix the runs, or pass --partial for a trial analysis")
        return 1
    rows = report.ablation_rows([r for r in in_scope if r["variant"] in variants and int(r["seed"]) in seeds
                                 and r["severity"] in severities])
    means = ag.scenario_means(rows)
    labels = {v: ecfg["variant_labels"].get(v, v) for v in variants}
    friedman, pairs, blocks, tables = report.tests(means, variants, reference, others, cfg, metrics)
    desc = report.descriptive(rows)
    planned, used = int(ecfg["n_seeds"]), sorted({int(r["seed"]) for r in rows})
    mean_y = {m: dict(zip(variants, tables[m][1].mean(axis=0))) for m in metrics}
    written = [report.write_table(summary / f"descriptive_{stamp}.csv", desc),
               report.write_table(summary / f"friedman_{stamp}.csv", friedman),
               report.write_table(summary / f"pairwise_{stamp}.csv", pairs),
               report.write_table(summary / f"blocks_{stamp}.csv", blocks),
               write_text(summary / f"tables_{stamp}.tex", "\n".join([
                   "% Bảng ablation WIR-GA, sinh bởi scripts/analyze_results.py; không sửa tay (chạy lại để cập nhật).",
                   lt.ablation_table(friedman, pairs, mean_y, reference, others, labels, used, planned,
                                     float(cfg["alpha"]), args.partial)]))]
    for f in friedman:
        print(f"{f['metric']:11s} Friedman N={f['n_blocks']} chi2={f['statistic']:.2f} p_perm={f['p_perm']:.3g}")
    for p in pairs:
        print(f"  {p['metric']:11s} {reference} vs {p['baseline']:10s} median d={p['median_d']:+.3f} "
              f"W/T/L={p['wins']}/{p['ties']}/{p['losses']} p={p['p']:.3g} holm={p['holm_p']:.3g}")
    if not args.no_figures:
        for m, (_, y) in tables.items():
            written.append(plots.block_boxplot(fig_dir / f"block_{m}_{stamp}.png", y, variants, m))
    for w in written:
        print("wrote", w)
    return 0


def scalability_main(args: argparse.Namespace, cfg: dict, ecfg: dict, exp_dir: Path, stamp: str) -> int:
    """Scalability (I33): coverage (levels x algorithms x seeds), table per level and path set time table, LaTeX, figures.

    Descriptive only (one map, nested levels: no test). Levels, severity, seeds and algorithms come from
    configs/scalability.yaml; --seeds / --algorithms narrow them for a trial.
    """
    scfg = load_config("configs/scalability.yaml")
    algorithms = args.algorithms or list(scfg["algorithms"])
    seeds = args.seeds if args.seeds is not None else list(range(int(scfg["n_seeds"])))
    rho = float(ecfg["rho"])
    res = ag.load_results(exp_dir, args.runs, ag.Rerun.from_config(cfg.get("rerun")),
                          ecfg.get("replaced", ()))
    if len(set(res.time_limit.values())) > 1:
        raise SystemExit(f"runs use different time limits {res.time_limit}: T_max of t_feas is ambiguous")
    rows = ag.with_metrics(res, cfg["anytime"], ag.VolumeInfo.from_configs(rho))
    in_scope = [r for r in rows if r["algorithm"] in algorithms]
    problems = list(res.problems) + ag.bad_gaps(in_scope) + ag.bad_volumes(in_scope)
    expected = scr.expected_scenarios(scfg, load_config("configs/events.yaml"), rho, seeds)
    problems += ag.check_coverage(rows, expected, algorithms)
    counts = Counter((p["problem"], p["algorithm"]) for p in problems)
    print(f"{len(res.rows)} rows from {len(res.time_limit)} runs; {len(expected)} expected scenarios x {len(algorithms)} algorithms")
    for (prob, alg), n in sorted(counts.items()):
        print(f"  {prob:10s} {alg:12s} {n}")
    blocking_kinds = BLOCKING + (("old_code",) if ecfg.get("rerun_required") else ())
    blocking = [p for p in problems if p["problem"] in blocking_kinds]
    summary, fig_dir = output_dirs(exp_dir, args, stamp)
    print("wrote", report.write_table(summary / f"coverage_{stamp}.csv", problems or [{"problem": "none"}]))
    if args.coverage_only:
        return 0
    if blocking and not args.partial:
        print(f"{len(blocking)} blocking coverage problems: fix the runs, or pass --partial for a trial analysis")
        return 1
    levels = {inst for inst, _ in scr.levels_of(scfg)}
    rows = [r for r in in_scope if int(r["seed"]) in seeds and r["instance"] in levels and r["severity"] == scfg["severity"]]
    min_reach = float(ecfg["min_reach"])
    level_rows = scr.level_table(rows, algorithms, scfg, min_reach)
    path_rows = scr.path_set_table(rows, scfg)
    labels = {a: cfg["labels"].get(a, a) for a in algorithms}
    used = sorted({int(r["seed"]) for r in rows})
    written = [report.write_table(summary / f"scalability_levels_{stamp}.csv", level_rows),
               report.write_table(summary / f"scalability_path_set_{stamp}.csv", path_rows),
               write_text(summary / f"tables_{stamp}.tex", "\n".join([
                   "% Bảng scalability, sinh bởi scripts/analyze_results.py; không sửa tay (chạy lại để cập nhật).",
                   lt.scalability_tables(level_rows, path_rows, algorithms, labels, used, int(scfg["n_seeds"]), min_reach,
                                         args.partial)]))]
    for r in level_rows:
        print(f"  {r['algorithm']:10s} K={r['K']:6d} reach {r['reach_rate']:5.1f}% FFR {r['ffr']:5.1f}% "
              f"T_feas {r['median_t_feas']:8.3f}s T ratio {r['t_ratio']:6.2f} b {r['exponent']:5.2f}")
    if not args.no_figures:
        written += plots.scalability_plots(fig_dir, level_rows, path_rows, labels, stamp)
    for w in written:
        print("wrote", w)
    return 0


def static_main(args: argparse.Namespace, ecfg: dict, exp_dir: Path, stamp: str, all_labels: dict) -> int:
    """Phase 1 static table (I30 b): coverage, per-network and group tables (CSV) and LaTeX; no test."""
    scfg = load_config("configs/static.yaml")
    algorithms = args.algorithms or ecfg["algorithms"]
    n_seeds = {a: int(scfg["n_seeds"][a]) for a in algorithms}
    networks = {ds: split_instance_names(ds, ecfg["split"]) for ds in scfg["datasets"]}
    rows, problems = sr.load_static(exp_dir, args.runs)
    problems += sr.check_static_coverage(rows, networks, n_seeds)
    counts = Counter((p["problem"], p["algorithm"]) for p in problems)
    print(f"{len(rows)} rows; {sum(len(v) for v in networks.values())} expected networks")
    for (prob, alg), n in sorted(counts.items()):
        print(f"  {prob:10s} {alg:12s} {n}")
    summary, _ = output_dirs(exp_dir, args, stamp)
    print("wrote", report.write_table(summary / f"coverage_{stamp}.csv", problems or [{"problem": "none"}]))
    if args.coverage_only:
        return 0
    blocking = [p for p in problems if p["problem"] in ("missing", "duplicate")]
    if blocking and not args.partial:
        print(f"{len(blocking)} blocking coverage problems: fix the runs, or pass --partial")
        return 1
    nets = sr.network_table(rows, algorithms, ecfg["size_bounds"])
    groups = sr.group_table(nets, algorithms)
    labels = {a: all_labels.get(a, a) for a in algorithms}
    sd_for = next((a for a in algorithms if n_seeds[a] > 1), None)
    tex = summary / f"static_tables_{stamp}.tex"
    tex.parent.mkdir(parents=True, exist_ok=True)
    with tex.open("x") as f:
        f.write(sr.latex_tables(groups, nets, algorithms, labels, sd_for))
    for g in groups:
        print(f"  {g['dataset']:12s} {g['size']:6s} N={g['n_networks']:2d} " + "  ".join(
            f"{labels[a]} {g[f'{a}_mean_gap']:.2f}% (med {g[f'{a}_median_gap']:.2f}) FFR {g[f'{a}_ffr']:.0f}%"
            for a in algorithms))
    for w in (report.write_table(summary / f"static_networks_{stamp}.csv", nets),
              report.write_table(summary / f"static_groups_{stamp}.csv", groups), tex):
        print("wrote", w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
