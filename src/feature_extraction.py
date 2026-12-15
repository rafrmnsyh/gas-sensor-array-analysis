"""Fitur domain waktu (definisi di laporan) dan EDA respons-konsentrasi untuk UCI 322."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocessing as pp  # noqa: E402
from config import GPDATA, T_WARMUP, TABLES  # noqa: E402

TYPES = ["TGS2602", "TGS2602", "TGS2600", "TGS2600", "TGS2610", "TGS2610", "TGS2620", "TGS2620"] * 2  # urutan resmi UCI


def time_features(x: np.ndarray) -> dict:
    """mean, median, std (ddof=1), var, RMS=sqrt(mean x^2), min, max, p2p=max-min, skewness=m3/m2^1.5, kurtosis=m4/m2^2 (non-excess)."""
    m = x.mean(); d = x - m
    m2, m3, m4 = (d ** 2).mean(), (d ** 3).mean(), (d ** 4).mean()
    with np.errstate(invalid="ignore", divide="ignore"):      # sinyal konstan: skew/kurt tak terdefinisi -> NaN
        skew, kurt = m3 / m2 ** 1.5, m4 / m2 ** 2
    return {"mean": m, "median": float(np.median(x)), "std": x.std(ddof=1), "var": x.var(ddof=1),
            "rms": float(np.sqrt((x ** 2).mean())), "min": x.min(), "max": x.max(), "p2p": float(np.ptp(x)),
            "skew": skew, "kurt": kurt}


def sensor_feature_table(name: str) -> list[dict]:
    d = np.load(pp.build_1hz_cache(name))
    t, S = d["t"], d["S"]
    m = t >= T_WARMUP
    rows = []
    for c in range(16):
        f = time_features(S[m, c])
        f.update(channel=c + 1, type=TYPES[c])
        rows.append(f)
    with open(TABLES / f"features_{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["channel", "type"] + list(rows[0].keys())[:-2])
        w.writeheader(); w.writerows(rows)
    return rows


def plateau_points(sp: np.ndarray, lnG: np.ndarray, min_len: int = 100, tail: int = 20, t0: int = int(T_WARMUP)):
    """Plateau set point (kedua gas konstan >= min_len s): rata-rata lnG pada `tail` detik terakhir plateau."""
    ch = np.nonzero(np.any(np.diff(sp, axis=0) != 0, axis=1))[0] + 1
    edges = np.concatenate([[0], ch, [len(sp)]])
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        if b - a >= min_len and a >= t0:
            out.append((sp[a, 0], sp[a, 1], lnG[b - tail:b].mean(0)))
    return out


def single_gas_scatter(name: str = "ethylene_CO"):
    """Titik plateau gas tunggal (gas lain = 0), disimpan untuk GNUPlot; kembalikan Pearson r dan kemiringan log-log."""
    d = np.load(pp.build_1hz_cache(name))
    lnG = np.log(np.clip(d["S"], 1e-3, None))
    P = plateau_points(d["sp"], lnG)
    co = np.array([(p[0], p[2][4]) for p in P if p[1] == 0 and p[0] > 0])
    et = np.array([(p[1], p[2][4]) for p in P if p[0] == 0 and p[1] > 0])
    z = np.array([p[2][4] for p in P if p[0] == 0 and p[1] == 0])
    np.savetxt(GPDATA / "scatter_co.dat", co, header="co_ppm lnG_ch5", fmt="%.6g")
    np.savetxt(GPDATA / "scatter_ce.dat", et, header="c2h4_ppm lnG_ch5", fmt="%.6g")
    res = {"n_plateaus": len(P), "n_co_only": len(co), "n_c2h4_only": len(et), "n_zero": len(z),
           "lnG_zero_mean": float(z.mean()) if len(z) else None}
    for nm, a in (("co", co), ("c2h4", et)):
        if len(a) > 3:
            res[f"pearson_lin_{nm}"] = float(np.corrcoef(a[:, 0], a[:, 1])[0, 1])
            res[f"pearson_loglin_{nm}"] = float(np.corrcoef(np.log(a[:, 0]), a[:, 1])[0, 1])
            res[f"slope_lnG_vs_ln_c_{nm}"] = float(np.polyfit(np.log(a[:, 0]), a[:, 1], 1)[0])
    return res


def correlation_matrix(name: str = "ethylene_CO") -> np.ndarray:
    d = np.load(pp.build_1hz_cache(name))
    m = d["t"] >= T_WARMUP
    R = np.corrcoef(np.log(np.clip(d["S"][m], 1e-3, None)).T)
    np.savetxt(GPDATA / f"corr_{name}.dat", R, fmt="%.4f")
    return R
