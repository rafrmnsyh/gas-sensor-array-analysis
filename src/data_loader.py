"""Loader chunked untuk UCI 322 (Gas sensor array under dynamic gas mixtures).

Nama kolom konsentrasi dibaca dari header (urutan berbeda antar file), bukan dari posisi.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "uci322" / "gas+sensor+array+under+dynamic+gas+mixtures"
FILES = {"ethylene_CO": "ethylene_CO.txt", "ethylene_methane": "ethylene_methane.txt"}
N_SENSORS = 16
SENSOR_COLS = [f"ch{i}" for i in range(1, N_SENSORS + 1)]


def parse_header(path: Path) -> list[str]:
    """Kembalikan nama 19 kolom: time_s, <gas>_ppm, ethylene_ppm, ch1..ch16."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        head = fh.readline()
    m = re.match(r"\s*Time \(seconds\),\s*(\w+) conc \(ppm\),\s*(\w+) conc \(ppm\)", head)
    if not m:
        raise ValueError(f"Header tidak dikenali di {path.name}: {head!r}")
    return ["time_s", f"{m.group(1).lower()}_ppm", f"{m.group(2).lower()}_ppm", *SENSOR_COLS]


def iter_chunks(name: str, chunksize: int = 500_000) -> Iterator[pd.DataFrame]:
    """Baca satu file per chunk (float64 -> float32 untuk sensor, time tetap float64)."""
    path = RAW_DIR / FILES[name]
    cols = parse_header(path)
    dtypes = {c: "float32" for c in cols[1:]} | {"time_s": "float64"}
    yield from pd.read_csv(path, sep=r"\s+", skiprows=1, names=cols, dtype=dtypes, chunksize=chunksize)
