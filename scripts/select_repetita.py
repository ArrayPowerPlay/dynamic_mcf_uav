"""Download REPETITA graphs, screen and choose networks, then download the chosen traffic matrices.

Usage: uv run python scripts/select_repetita.py [--dry-run] [--raw-dir data/raw/repetita]

Steps (docs/datasets/DATA_PREPARATION.md section 4): fetch every .graph file of the pinned commit,
clean it with the REPETITA loader, drop empty / flowless / too large networks and near-duplicate
snapshots, draw networks per size bin and one matrix per network, replace drawn networks that have mostly
co-located links by a second draw from the same bin (all draws seeded from configs/repetita.yaml),
fetch only the chosen .demands files, and write
<raw-dir>/SELECTION.json plus the sha256 of every downloaded file in data/raw/MANIFEST.json.
--dry-run downloads graphs only and prints the numbers without choosing or writing the selection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.loaders.repetita import EmptyNetworkError, all_pairs_flow_count, load_repetita  # noqa: E402
from src.core.loaders.repetita_select import (NetworkInfo, choose, colocated_share, link_signature,  # noqa: E402
                                              pick_matrix, replace_colocated, screen, size_bin)
from src.core.utils import load_config, make_rng  # noqa: E402

MANIFEST = ROOT / "data" / "raw" / "MANIFEST.json"


def _get(url: str) -> bytes:
    """Fetch a URL and return its body (raises on HTTP errors)."""
    with urllib.request.urlopen(url, timeout=60) as resp:
        return resp.read()


def list_files(cfg: dict) -> dict[str, list[int]]:
    """Return {network name: [available matrix numbers]} for the pinned commit."""
    api = f"https://api.github.com/repos/{cfg['repo']}/git/trees/{cfg['commit']}?recursive=1"
    nets: dict[str, list[int]] = {}
    for item in json.loads(_get(api))["tree"]:
        path = item["path"]
        if not path.startswith(cfg["data_dir"] + "/"):
            continue
        fname = path.rsplit("/", 1)[1]
        if fname.endswith(".graph"):
            nets.setdefault(fname[:-6], [])
        elif m := re.fullmatch(r"(.+)\.(\d+)\.demands", fname):
            nets.setdefault(m.group(1), []).append(int(m.group(2)))
    return {k: sorted(v) for k, v in nets.items()}


def fetch(cfg: dict, fname: str, out: Path, manifest: dict) -> Path:
    """Download one file of the pinned commit into `out` if missing, and record its sha256."""
    dest = out / fname
    path = f"{cfg['data_dir']}/{fname}"
    if not dest.exists():
        dest.write_bytes(_get(f"https://raw.githubusercontent.com/{cfg['repo']}/{cfg['commit']}/{path}"))
    manifest[f"repetita/{fname}"] = {
        "source": f"github.com/{cfg['repo']}@{cfg['commit']}:{path}",
        "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
    }
    return dest


def main() -> None:
    """Run the selection described in the module docstring."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "repetita"))
    ap.add_argument("--dry-run", action="store_true", help="graphs only: print numbers, write no selection")
    args = ap.parse_args()
    cfg = load_config("configs/repetita.yaml")
    area_km = load_config("configs/uav.yaml")["area_km"]
    out = Path(args.raw_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}

    nets = list_files(cfg)
    excluded: dict[str, str] = {}
    infos: list[NetworkInfo] = []
    for name in sorted(nets):
        graph = fetch(cfg, f"{name}.graph", out, manifest)
        try:
            raw = load_repetita(graph)
        except EmptyNetworkError:
            excluded[name] = "all_nodes_at_origin"
            continue
        infos.append(NetworkInfo(name, all_pairs_flow_count(raw), link_signature(raw),
                                 colocated_share(raw, area_km, cfg["colocated_tol_km"])))

    rng = make_rng(cfg["seed"], 5)
    kept, ex2 = screen(infos, cfg["max_flows"], cfg["dedupe"], cfg["dedupe_jaccard"], rng)
    excluded.update(ex2)
    reasons = {}
    for r in excluded.values():
        reasons[r.split(":")[0]] = reasons.get(r.split(":")[0], 0) + 1
    by_bin = [sum(size_bin(i.flows, cfg["bin_edges"]) == b for i in kept) for b in range(len(cfg["per_bin"]))]
    print(f"{len(nets)} networks; excluded {reasons}; kept {len(kept)} by size bin {by_bin}")
    if args.dry_run:
        MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))
        return

    chosen = choose(kept, cfg["bin_edges"], cfg["per_bin"], rng)
    # every first-draw network gets its matrix from `rng`, replaced or not, so the networks that stay
    # keep the same matrices as without the co-location check
    matrices = {info.name: pick_matrix(nets[info.name], rng) for members in chosen.values() for info in members}
    chosen, replaced = replace_colocated(chosen, kept, cfg["bin_edges"], cfg["max_colocated_share"],
                                         make_rng(cfg["seed"], 7))
    rng_new = make_rng(cfg["seed"], 8)
    selected = []
    for b, members in chosen.items():
        for info in members:
            matrix = matrices.get(info.name)
            if matrix is None:  # a replacement: its matrix comes from its own stream
                matrix = pick_matrix(nets[info.name], rng_new)
            fetch(cfg, f"{info.name}.{matrix:04d}.demands", out, manifest)
            selected.append({"network": info.name, "matrix": matrix, "flows": info.flows, "bin": int(b),
                             "colocated": round(info.colocated, 3)})
    selected.sort(key=lambda s: s["network"])
    doc = {"config": cfg, "n_networks_total": len(nets), "selected": selected, "excluded": excluded,
           "replaced_colocated": replaced}
    (out / "SELECTION.json").write_text(json.dumps(doc, indent=1, sort_keys=True))
    MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))
    print(f"replaced (mostly co-located links): {replaced}")
    print(f"selected {len(selected)} networks -> {out / 'SELECTION.json'}")


if __name__ == "__main__":
    main()
