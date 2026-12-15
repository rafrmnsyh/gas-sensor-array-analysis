"""UCI 322 / 308 / 270 -> bentuk seragam X(N, L, C) + metadata (cache/<key>.npz + .json).
Skema SAMA dengan enose_dashboard: targets{nama:(reg|cls, nilai)}, groups{nama:[...]}. Jalankan: python prepare.py [key ...]
Tambahan skema: meta["time_axis"] (False => baseline & smoothing tidak berlaku, sumbu L bukan waktu)."""
import sys, os, json
import numpy as np, pandas as pd

EAS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(EAS, "data", "raw")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
os.makedirs(OUT, exist_ok=True)
NB = 5            # jumlah blok grup: 322 = 5 blok waktu berurutan, 308 = 5 batch (jadi 5-fold di semua dataset)
CLS_NOTE = {}


def save(key, X, sensors, targets, groups, title, desc, default_target, xlabel, time_axis, extra=None):
    X = np.asarray(X, np.float32)
    assert X.ndim == 3 and X.shape[2] == len(sensors), (X.shape, len(sensors))
    np.savez_compressed(os.path.join(OUT, key + ".npz"), X=X)
    meta = dict(key=key, title=title, description=desc, sensors=list(sensors), default_target=default_target,
                xlabel=xlabel, shape=list(X.shape), time_axis=time_axis, extra=extra or {},
                targets={k: dict(type=t, values=[(float(v) if t == "reg" else str(v)) for v in vals]) for k, (t, vals) in targets.items()},
                groups={k: [str(v) for v in vals] for k, vals in groups.items()})
    json.dump(meta, open(os.path.join(OUT, key + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"[{key}] X={X.shape} targets={list(targets)} groups={ {k: len(set(v)) for k, v in groups.items()} } nan={np.isnan(X).mean():.4f}", flush=True)


def p_uci322():
    d = np.load(os.path.join(EAS, "data", "processed", "uci322_ethylene_CO_1hz.npz"))
    S, sp, names = d["S"], d["sp"], [str(s) for s in d["sp_names"]]
    print("322 sp_names", names, "sp max", sp.max(0), "S nan", np.isnan(S).mean())
    W = 60                                   # jendela 60 s tanpa tumpang tindih
    t0 = int(np.searchsorted(d["t"], 1200.0))  # buang warm-up t<1200 s (aturan dosen, config.T_WARMUP)
    S, sp = S[t0:], sp[t0:]
    n = len(S) // W
    keep = [c for c in range(16) if c != 1]  # kanal 2 rusak di ethylene_CO (validation_uci322.json) -> dibuang
    X = S[: n * W].reshape(n, W, 16)[:, :, keep]
    spw = sp[: n * W].reshape(n, W, 2).mean(1)
    co_i = [i for i, s in enumerate(names) if "co" in s.lower() and "eth" not in s.lower()][0]
    et_i = [i for i, s in enumerate(names) if "eth" in s.lower()][0]
    co, et = spw[:, co_i], spw[:, et_i]
    # kelas campuran dari ambang 0.5 ppm pada rata-rata setpoint jendela (label turunan, bukan label asli dataset)
    cls = np.where((co > .5) & (et > .5), "CO+etilena", np.where(co > .5, "CO", np.where(et > .5, "etilena", "udara")))
    blk = np.minimum(np.arange(n) * NB // n, NB - 1)
    save("uci322", X, [f"ch{c + 1}" for c in keep],
         {"CO (ppm)": ("reg", co), "etilena (ppm)": ("reg", et), "kelas gas (turunan)": ("cls", cls)},
         {"blok waktu": [f"B{b + 1}" for b in blk]}, "UCI 322 - Gas mixtures dinamis (etilena-CO)",
         "15 sensor MOX (ch2 dibuang), 100 Hz -> 1 Hz, jendela 60 s (warm-up 1200 s dibuang). Target = rata-rata setpoint jendela. Grup = 5 blok waktu berurutan.",
         "CO (ppm)", "detik dalam jendela", True, {"window_s": W, "warmup_s": 1200, "dropped": ["ch2"]})


def p_uci308():
    r = pd.read_csv(os.path.join(RAW, "uci308", "rawdata.csv.gz"))
    f = pd.read_csv(os.path.join(RAW, "uci308", "features.csv")).sort_values("exp").reset_index(drop=True)
    tc = [c for c in r.columns if c.startswith("dR_t")]
    assert len(tc) == 7500
    L = 250                                   # 7500 titik -> 250 (rata-rata blok 30 titik)
    exps = f["exp"].tolist()
    X = np.full((len(exps), L, 16), np.nan, np.float32)
    for i, e in enumerate(exps):
        g = r[r["exp"] == e].sort_values("sensor")
        assert len(g) == 16, (e, len(g))
        X[i] = g[tc].values.reshape(16, L, 7500 // L).mean(2).T
    save("uci308", X, [f"S{i}" for i in range(1, 17)],
         {"aseton (ppm)": ("reg", f["ace_conc"]), "etanol (ppm)": ("reg", f["eth_conc"]), "kelas gas": ("cls", f["gas"])},
         {"batch": f["batch"]}, "UCI 308 - Flow modulation (16 sensor)",
         "58 eksperimen x 16 sensor, dR(t) 7500 titik -> 250 (rata-rata blok). Grup = batch (hari/sesi).",
         "etanol (ppm)", "indeks waktu (blok 30 titik)", True, {"block": 7500 // L})


def p_uci270():
    rows, gas, conc, bt = [], [], [], []
    for b in range(1, 11):
        for ln in open(os.path.join(RAW, "uci270", f"batch{b}.dat")):
            t = ln.split()
            g, c = t[0].split(";")
            v = np.zeros(128, np.float32)
            for kv in t[1:]:
                i, x = kv.split(":"); v[int(i) - 1] = float(x)
            rows.append(v); gas.append(int(g)); conc.append(float(c)); bt.append(b)
    A = np.array(rows).reshape(-1, 16, 8)          # fitur 1..128 = 16 sensor x 8 deskriptor
    X = A.transpose(0, 2, 1)                       # (N, 8, 16): L = indeks deskriptor, BUKAN waktu
    names = {1: "etanol", 2: "etilena", 3: "amonia", 4: "asetaldehida", 5: "aseton", 6: "toluena"}
    save("uci270", X, [f"S{i}" for i in range(1, 17)],
         {"konsentrasi (ppmv)": ("reg", conc), "kelas gas": ("cls", [names[g] for g in gas])},
         {"batch": [f"batch{b}" for b in bt]}, "UCI 270 - Drift 10 batch (16 sensor)",
         "13910 sampel, 16 sensor x 8 deskriptor ringkasan (bukan sinyal waktu). Grup = batch 1-10 (uji drift).",
         "konsentrasi (ppmv)", "indeks deskriptor (1-8)", False)


ALL = dict(uci322=p_uci322, uci308=p_uci308, uci270=p_uci270)
if __name__ == "__main__":
    for k in (sys.argv[1:] or ALL):
        ALL[k]()
