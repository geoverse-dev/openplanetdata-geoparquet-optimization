"""Load named geographic benchmark windows from a versioned CSV."""

from __future__ import annotations

import csv
from pathlib import Path

COLUMNS = ("minx", "miny", "maxx", "maxy")


def load_windows(path: Path) -> dict[str, tuple[float, float, float, float]]:
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    windows: dict[str, tuple[float, float, float, float]] = {}
    if not rows:
        raise ValueError(f"window file has no rows: {path}")
    for row in rows:
        name = row.get("name", "").strip()
        if not name or name in windows:
            raise ValueError(f"invalid or duplicate window name in {path}: {name!r}")
        values = tuple(float(row[column]) for column in COLUMNS)
        minx, miny, maxx, maxy = values
        if not (minx < maxx and miny < maxy):
            raise ValueError(f"invalid window bounds for {name}: {values}")
        windows[name] = values
    return windows
