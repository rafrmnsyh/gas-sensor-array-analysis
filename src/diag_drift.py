"""Diagnosis drift baseline sensor (kondisi konsentrasi nol) pada UCI 322 etilena-CO -> results/analysis/drift_diag.json"""
import json
import sys
sys.path.insert(0, "src")
import numpy as np
from config import ANALYSIS
from pinn import load_series, GOOD, I0, I1

y, cx, ce, sp = load_series()
ns = len(y)
tt = np.arange(ns)
z = np.convolve(np.logical_and(cx < 0.02, ce < 0.02).astype(int), np.ones(100, int), "same") == 100
chs = (4, 5, 9, 10, 13, 14)
sel = [GOOD.index(c) for c in chs]
out = {"channels": chs, "baseline_lnG": {}, "std_lnG": {}}
for nm, (a, b) in {"train1": (I0, 12600), "train2": (12600, I1), "test1": (I1, 33000), "test2": (33000, ns)}.items():
    m = np.logical_and(z, np.logical_and(tt >= a, tt < b))
    out["baseline_lnG"][nm] = {"n": int(m.sum()), **{f"ch{c}": float(y[m][:, i].mean()) for c, i in zip(chs, sel)}}
for nm, (a, b) in {"train": (I0, I1), "test": (I1, ns)}.items():
    out["std_lnG"][nm] = {f"ch{c}": float(y[a:b, i].std()) for c, i in zip(chs, sel)}
out["baseline_shift_train1_to_test2"] = {f"ch{c}": out["baseline_lnG"]["test2"][f"ch{c}"] - out["baseline_lnG"]["train1"][f"ch{c}"] for c in chs}
(ANALYSIS / "drift_diag.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out["baseline_shift_train1_to_test2"]), out["std_lnG"]["test"])
