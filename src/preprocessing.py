"""Preprocessing UCI 322: cache mentah float32, grid seragam 100 Hz, desimasi dua tahap 100->10->1 Hz."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DT_RAW, INTER, PROC  # noqa: E402
from data_loader import FILES, N_SENSORS, iter_chunks, parse_header, RAW_DIR  # noqa: E402
from signal_processing import decimate_fir, fir_lowpass  # noqa: E402

# Stage 1: 100->10 Hz, pita lolos 4 Hz, tepi henti 6 Hz (= 10-4, bebas aliasing di pita lolos), A=80 dB
# Stage 2: 10->1 Hz, pita lolos 0.4 Hz, tepi henti 0.6 Hz
STAGES = [dict(m=10, fs=100.0, fc=5.0, trans=2.0, fp=4.0, fstop=6.0),
          dict(m=10, fs=10.0, fc=0.5, trans=0.2, fp=0.4, fstop=0.6)]


def stage_taps(i: int) -> np.ndarray:
    s = STAGES[i]
    return fir_lowpass(s["fc"], s["fs"], s["trans"], 80.0)


def build_raw_cache(name: str) -> tuple[Path, Path]:
    """Alirkan berkas teks -> t (float64) dan X (float32, N x 18: set point 2 + 16 sensor). Idempoten."""
    ft, fx = INTER / f"{name}_t.npy", INTER / f"{name}_X.npy"
    if ft.exists() and fx.exists():
        return ft, fx
    n = sum(1 for _ in open(RAW_DIR / FILES[name], "rb")) - 1
    t = np.lib.format.open_memmap(ft, mode="w+", dtype=np.float64, shape=(n,))
    x = np.lib.format.open_memmap(fx, mode="w+", dtype=np.float32, shape=(n, 2 + N_SENSORS))
    i = 0
    for ch in iter_chunks(name):
        k = len(ch)
        t[i:i + k] = ch["time_s"].to_numpy()
        x[i:i + k] = ch.iloc[:, 1:].to_numpy(dtype=np.float32)
        i += k
    assert i == n
    t.flush(); x.flush()
    return ft, fx


def timestamp_report(t: np.ndarray) -> dict:
    dt = np.round(np.diff(t), 2)
    skipped = np.clip(np.round(dt / DT_RAW).astype(int) - 1, 0, None)
    return {"n_samples": int(len(t)), "dup_stamps": int((dt == 0).sum()),
            "skipped_stamps": int(skipped.sum()), "n_dt_0.02": int((dt == 0.02).sum()),
            "n_gaps_gt_0.02": int((dt > 0.02).sum()), "max_gap_s": float(dt.max()),
            "median_dt_s": float(np.median(dt)), "t_end_s": float(t[-1])}


class UniformGrid:
    """Interpolasi ke grid 100 Hz. Cap waktu duplikat dirata-ratakan; sensor linear, set point zero-order-hold."""

    def __init__(self, t: np.ndarray):
        self.u, self.inv = np.unique(t, return_inverse=True)
        self.cnt = np.bincount(self.inv).astype(float)
        self.tg = np.arange(0.0, self.u[-1] + 1e-9, DT_RAW)
        self.idx = np.clip(np.searchsorted(self.u, self.tg, side="right") - 1, 0, len(self.u) - 1)

    def sensor(self, x: np.ndarray) -> np.ndarray:
        xm = np.bincount(self.inv, weights=x.astype(np.float64)) / self.cnt
        return np.interp(self.tg, self.u, xm)

    def setpoint(self, x: np.ndarray) -> np.ndarray:
        xm = np.bincount(self.inv, weights=x.astype(np.float64)) / self.cnt
        return xm[self.idx]


def decimate_chain(x100: np.ndarray, with_x10: bool = False):
    x10 = decimate_fir(x100, int(STAGES[0]["m"]), stage_taps(0))
    x1 = decimate_fir(x10, int(STAGES[1]["m"]), stage_taps(1))
    return (x10, x1) if with_x10 else x1


def build_1hz_cache(name: str) -> Path:
    """Cache 1 Hz (data/processed): t1, set point (2), sensor (16). Set point diambil ZOH setiap 1 s (tanpa filter)."""
    out = PROC / f"uci322_{name}_1hz.npz"
    if out.exists():
        return out
    ft, fx = build_raw_cache(name)
    t = np.load(ft)
    X = np.load(fx, mmap_mode="r")
    g = UniformGrid(t)
    n1 = len(g.tg[::100])
    S = np.zeros((n1, N_SENSORS))
    for j in range(N_SENSORS):
        x1 = decimate_chain(g.sensor(np.asarray(X[:, 2 + j])))
        S[:, j] = x1[:n1]
    sp = np.stack([g.setpoint(np.asarray(X[:, k]))[::100] for k in (0, 1)], axis=1)
    cols = parse_header(RAW_DIR / FILES[name])
    np.savez(out, t=g.tg[::100], sp=sp, S=S, sp_names=np.array(cols[1:3]))
    return out
