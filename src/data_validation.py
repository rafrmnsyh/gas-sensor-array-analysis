"""Validasi data mentah UCI 322 (streaming, RAM kecil). Output: results/analysis/validation_uci322.json"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_loader import FILES, ROOT, SENSOR_COLS, RAW_DIR, iter_chunks, parse_header  # noqa: E402


def validate(name: str) -> dict:
    cols = parse_header(RAW_DIR / FILES[name])
    gas_col = cols[1]
    n = 0
    nan = 0
    prev_row = None
    consec_dup = 0
    last_t = None
    dt_counts: dict[float, int] = {}
    t_first = t_last = None
    t_nonmono = 0
    s = {c: {"min": np.inf, "max": -np.inf, "sum": 0.0, "n_le0": 0} for c in SENSOR_COLS}
    conc = {c: {"min": np.inf, "max": -np.inf} for c in cols[1:3]}
    sp_changes = {c: 0 for c in cols[1:3]}
    last_sp = {c: None for c in cols[1:3]}
    for ch in iter_chunks(name):
        n += len(ch)
        nan += int(ch.isna().sum().sum())
        t = ch["time_s"].to_numpy()
        if t_first is None:
            t_first = float(t[0])
        t_last = float(t[-1])
        full = np.concatenate(([last_t], t)) if last_t is not None else t
        dt = np.round(np.diff(full), 2)
        t_nonmono += int((dt < 0).sum())
        vals, cnt = np.unique(dt, return_counts=True)
        for v, c in zip(vals, cnt):
            dt_counts[float(v)] = dt_counts.get(float(v), 0) + int(c)
        last_t = float(t[-1])
        arr = ch.to_numpy(dtype=np.float64)
        d = (arr[1:] == arr[:-1]).all(axis=1)
        consec_dup += int(d.sum()) + (int((arr[0] == prev_row).all()) if prev_row is not None else 0)
        prev_row = arr[-1]
        for c in SENSOR_COLS:
            x = ch[c].to_numpy(dtype=np.float64)
            s[c]["min"] = min(s[c]["min"], float(x.min()))
            s[c]["max"] = max(s[c]["max"], float(x.max()))
            s[c]["sum"] += float(x.sum())
            s[c]["n_le0"] += int((x <= 0).sum())
        for c in cols[1:3]:
            x = ch[c].to_numpy()
            conc[c]["min"] = min(conc[c]["min"], float(x.min()))
            conc[c]["max"] = max(conc[c]["max"], float(x.max()))
            first = last_sp[c]
            seq = np.concatenate(([first], x)) if first is not None else x
            sp_changes[c] += int((np.diff(seq) != 0).sum())
            last_sp[c] = float(x[-1])
    top_dt = dict(sorted(dt_counts.items(), key=lambda kv: -kv[1])[:6])
    return {
        "file": FILES[name], "columns": cols, "gas_col": gas_col, "n_rows": n, "n_nan": nan,
        "t_first": t_first, "t_last": t_last, "duration_h": (t_last - t_first) / 3600,
        "dt_top": top_dt, "dt_zero": dt_counts.get(0.0, 0), "dt_0.02": dt_counts.get(0.02, 0),
        "dt_negative": t_nonmono, "consecutive_duplicate_rows": consec_dup,
        "sensors": {c: {"min": v["min"], "max": v["max"], "mean": v["sum"] / n,
                        "pct_le0": 100 * v["n_le0"] / n} for c, v in s.items()},
        "concentration": conc, "setpoint_changes": sp_changes,
    }


def main() -> None:
    out = ROOT / "results" / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    res = {k: validate(k) for k in FILES}
    (out / "validation_uci322.json").write_text(json.dumps(res, indent=1))
    print("written", out / "validation_uci322.json")


if __name__ == "__main__":
    main()
