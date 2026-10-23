"""Download raw datasets into data/raw/ (idempotent, pinned to fixed commits).

Sources (the official hosts are not usable from here: sndlib.put.poznan.pl serves a TLS
certificate for another hostname, www.topology-zoo.org times out), so we use GitHub mirrors:
  - SNDlib native-format files: Subramanyam-Lab/RobustOptLagrangianDual.jl (data/SNDLIB, 26 nets)
  - Topology Zoo GML (+ Abilene/Internet2, GEANT): piotrjurkiewicz/topohub (data/topozoo, MIT)

Usage: uv run python scripts/download_data.py [--only sndlib|topology_zoo]
Writes data/raw/MANIFEST.json with source URL and sha256 for every file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

SOURCES = {
    "sndlib": {
        "repo": "Subramanyam-Lab/RobustOptLagrangianDual.jl",
        "commit": "cd5bfcb228799deee3b24aae869a8a0521953a63",
        "dir": "data/SNDLIB",
        "suffix": ".txt",
    },
    "topology_zoo": {
        "repo": "piotrjurkiewicz/topohub",
        "commit": "7a6cc7f6bdddad87ea3e63c4d73dcb3ca14f98cb",
        "dir": "data/topozoo",
        "suffix": ".gml",
    },
}


def _get(url: str) -> bytes:
    """Fetch a URL and return its body (raises on HTTP errors)."""
    with urllib.request.urlopen(url, timeout=60) as resp:
        return resp.read()


def download(name: str, manifest: dict) -> None:
    """Download all files of one source into data/raw/<name>/."""
    src = SOURCES[name]
    api = f"https://api.github.com/repos/{src['repo']}/git/trees/{src['commit']}?recursive=1"
    tree = json.loads(_get(api))["tree"]
    out = RAW / name
    out.mkdir(parents=True, exist_ok=True)
    for item in tree:
        path = item["path"]
        if not (path.startswith(src["dir"] + "/") and path.endswith(src["suffix"])):
            continue
        dest = out / Path(path).name
        if not dest.exists():
            raw_url = f"https://raw.githubusercontent.com/{src['repo']}/{src['commit']}/{path}"
            dest.write_bytes(_get(raw_url))
        manifest[f"{name}/{dest.name}"] = {
            "source": f"github.com/{src['repo']}@{src['commit']}:{path}",
            "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        }
    print(f"{name}: {sum(k.startswith(name + '/') for k in manifest)} files")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=list(SOURCES))
    args = ap.parse_args()
    manifest: dict = {}
    mpath = RAW / "MANIFEST.json"
    if mpath.exists():
        manifest = json.loads(mpath.read_text())
    for name in [args.only] if args.only else SOURCES:
        download(name, manifest)
    mpath.write_text(json.dumps(manifest, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
