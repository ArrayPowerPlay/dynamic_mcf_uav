"""Reader for the SNDlib native text format (NODES / LINKS / DEMANDS sections).

SNDlib links are undirected and their capacity is shared by both directions.
ADMISSIBLE_PATHS and META sections are ignored.
"""
from __future__ import annotations

import re
from pathlib import Path

from .base import RawDemand, RawLink, RawNetwork

_NODE = re.compile(r"^(\S+)\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)")
_LINK = re.compile(r"^(\S+)\s*\(\s*(\S+)\s+(\S+)\s*\)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s*\(([^)]*)\)")
_DEMAND = re.compile(r"^(\S+)\s*\(\s*(\S+)\s+(\S+)\s*\)\s+(\S+)\s+([-\d.eE+]+)")
_SECTION = re.compile(r"^(\w+)\s*\($")


def load_sndlib(path: str | Path) -> RawNetwork:
    """Parse one SNDlib native file into a RawNetwork (raises ValueError on bad lines)."""
    path = Path(path)
    nodes: dict[str, tuple[float, float] | None] = {}
    links: list[RawLink] = []
    demands: list[RawDemand] = []
    section = ""
    for lineno, line in enumerate(path.read_text(encoding="latin-1").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("?"):
            continue
        m = _SECTION.match(line)
        if m:
            section = m.group(1)
            continue
        if line == ")":
            section = ""
            continue
        try:
            if section == "NODES":
                m = _NODE.match(line)
                if m:
                    nodes[m.group(1)] = (float(m.group(2)), float(m.group(3)))
                else:
                    nodes[line.split()[0]] = None
            elif section == "LINKS":
                m = _LINK.match(line)
                if not m:
                    raise ValueError("unparsable link")
                nums = m.group(8).split()
                mods = [(float(nums[i]), float(nums[i + 1])) for i in range(0, len(nums) - 1, 2)]
                links.append(RawLink(m.group(1), m.group(2), m.group(3), float(m.group(4)), mods))
            elif section == "DEMANDS":
                m = _DEMAND.match(line)
                if not m:
                    raise ValueError("unparsable demand")
                demands.append(RawDemand(m.group(1), m.group(2), m.group(3), float(m.group(5))))
        except ValueError as exc:
            raise ValueError(f"{path.name}:{lineno}: {exc}: {line!r}") from exc
    return RawNetwork(path.stem, nodes, links, demands)
