"""Bagian 2 (P1: identifikasi sistem, multiple shooting) dan Bagian 3 (P2: masalah balik) untuk UCI 322 etilena-CO."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocessing as pp  # noqa: E402
import signal_processing as sp_  # noqa: E402
from config import ANALYSIS, DATASET, FAULTY_CH_CO, GPDATA, SEED, T_TRAIN_END, T_WARMUP, TAU_C, VAL_FRAC  # noqa: E402
from physics import MOXArray, chamber_response  # noqa: E402

GOOD = [c for c in range(1, 17) if c != FAULTY_CH_CO]
SX, SE = 100.0, 10.0                    # skala konsentrasi (ppm): CO, etilena
I0, I1 = int(T_WARMUP), int(T_TRAIN_END)
torch.set_num_threads(4)


def model_delays() -> tuple[int, int]:
    """Tunda transport (CO, etilena) dari median fit tangga **hanya rentang latih** (hindari kebocoran data uji)."""
    d = json.loads((ANALYSIS / "part1_metrics.json").read_text())["delay_by_gas_train_only_s"]
    return int(round(d["CO"])), int(round(d["C2H4"]))


def load_series(delays=None, chamber: bool = True):
    delays = delays or model_delays()
    d = np.load(pp.build_1hz_cache(DATASET))
    sp, S = d["sp"], d["S"]
    y = np.log(np.clip(S[:, [c - 1 for c in GOOD]], 1e-3, None))
    f = (lambda c, nd: chamber_response(c, TAU_C, nd)) if chamber else (lambda c, nd: np.concatenate([np.full(nd, c[0]), c[:len(c) - nd]]))
    cx = f(sp[:, 0], delays[0]) / SX
    ce = f(sp[:, 1], delays[1]) / SE
    return y, cx, ce, sp


def _g0_init(y, cx, ce):
    q = (cx[I0:I1] < 0.02) & (ce[I0:I1] < 0.02)
    return np.median(y[I0:I1][q], 0) if q.sum() > 50 else np.median(y[I0:I1], 0)


def train_p1(y, cx, ce, W=60, symmetric=False, iters=500, B=128, seed=SEED, log=None):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    m = MOXArray(_g0_init(y, cx, ce), symmetric)
    opt = torch.optim.Adam(m.parameters(), lr=0.05)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, iters)
    var = torch.tensor(y[I0:I1].var(0), dtype=torch.float32)
    Y, CX, CE = (torch.tensor(a, dtype=torch.float32) for a in (y, cx, ce))
    ar = torch.arange(W + 1)
    for it in range(iters):
        st = torch.tensor(rng.integers(I0, I1 - W - 1, B))
        ix = st[:, None] + ar
        sim = m.simulate(Y[ix[:, 0]], CX[ix[:, :W]], CE[ix[:, :W]])
        loss = (((sim - Y[ix[:, 1:]]) ** 2) / var).mean()
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        if log is not None and it % 100 == 0:
            log.append((it, float(loss.detach())))
    return m


@torch.no_grad()
def free_run(m, y, cx, ce, a, b, L=1000):
    """Free run diinisialisasi ulang tiap L detik dari keadaan terukur. Kembalikan R2 per sensor dan seri simulasi."""
    starts = np.arange(a, b - L, L)
    Y, CX, CE = (torch.tensor(v, dtype=torch.float32) for v in (y, cx, ce))
    ar = torch.arange(L)
    ix = torch.tensor(starts)[:, None] + ar
    sim = m.simulate(Y[ix[:, 0]], CX[ix], CE[ix]).numpy()          # prediksi y[s+1..s+L]
    meas = y[starts[:, None] + np.arange(L) + 1]
    sse = ((sim - meas) ** 2).sum((0, 1))
    sst = ((meas - meas.mean((0, 1))) ** 2).sum((0, 1))
    return 1 - sse / sst, starts, sim, meas


def run_part2(quick: bool = False) -> dict:
    t0 = time.time()
    y, cx, ce, sp = load_series()
    y_nc, cx_nc, ce_nc, _ = load_series(chamber=False)
    iters = 60 if quick else 500
    ns = len(y)
    a_te, b_te = I1, ns - 2
    res: dict = {"channels": GOOD, "delays_s": dict(zip(("CO", "C2H4"), model_delays())), "iters": iters, "W_base": 60, "tau_min_s": 1.0}

    def evaluate(m, yy, cxx, cee):
        r2tr = free_run(m, yy, cxx, cee, I0, I1)[0]
        r2te = free_run(m, yy, cxx, cee, a_te, b_te)[0]
        return r2tr, r2te

    log: list = []
    base = train_p1(y, cx, ce, 60, False, iters, log=log)
    r2tr, r2te = evaluate(base, y, cx, ce)
    res.update(r2_train=r2tr.tolist(), r2_test=r2te.tolist(),
               tau_up=base.tau_up.detach().tolist(), tau_down=base.tau_dn.detach().tolist(),
               beta=base.beta.detach().tolist(), g0=base.g0.detach().tolist(),
               kX=base.kx.detach().tolist(), kE=base.ke.detach().tolist(), loss_log=log)
    torch.save(base.state_dict(), ANALYSIS / "p1_base.pt")
    abl: dict = {}
    def summ(r2tr, r2te): return {"r2_train_median": float(np.median(r2tr)), "r2_test_median": float(np.median(r2te)),
                                   "r2_test_mean": float(np.mean(r2te)), "r2_test_min": float(np.min(r2te))}
    abl["asymmetric_base"] = summ(r2tr, r2te)
    sy = train_p1(y, cx, ce, 60, True, iters); abl["symmetric"] = summ(*evaluate(sy, y, cx, ce))
    nc = train_p1(y_nc, cx_nc, ce_nc, 60, False, iters); abl["no_chamber"] = summ(*evaluate(nc, y_nc, cx_nc, ce_nc))
    abl["W"] = {}
    for W in (30, 120):
        mW = train_p1(y, cx, ce, W, False, iters); abl["W"][str(W)] = summ(*evaluate(mW, y, cx, ce))
    abl["W"]["60"] = abl["asymmetric_base"]
    res["ablation"] = abl
    # figur: potongan uji 1000 s untuk tiga sensor
    _, starts, sim, meas = free_run(base, y, cx, ce, a_te, b_te)
    k = min(len(starts) - 1, 6)
    cols = [GOOD.index(c) for c in (4, 5, 9)]
    tt = starts[k] + 1 + np.arange(sim.shape[1])
    np.savetxt(GPDATA / "p1_sim.dat", np.column_stack([tt - starts[k], *[v for c in cols for v in (meas[k][:, c], sim[k][:, c])]]),
               header="t_s ch4_meas ch4_sim ch5_meas ch5_sim ch9_meas ch9_sim", fmt="%.6g")
    res["fig_segment_start_s"] = int(starts[k])
    res["runtime_s"] = time.time() - t0
    (ANALYSIS / "part2_metrics.json").write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------ Bagian 3
H = 10                                 # setengah lebar jendela: 2H+1 = 21 s


def _windows(yn: np.ndarray) -> np.ndarray:
    n, s = yn.shape
    idx = np.arange(n)[:, None] + np.arange(-H, H + 1)
    idx = np.clip(idx, 0, n - 1)
    return yn[idx].reshape(n, -1)


class Estimator(nn.Module):
    def __init__(self, nin: int, hid: int = 64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(nin, hid), nn.Tanh(), nn.Linear(hid, hid), nn.Tanh(), nn.Linear(hid, 2))

    def forward(self, x):
        return F.softplus(self.net(x))       # c >= 0 (ternormalisasi: CO/100, C2H4/10)


def _blocks(n_lo, n_hi, frac, rng, blk=200):
    nb = (n_hi - n_lo) // blk
    k = max(1, int(round(frac * nb)))
    pick = np.sort(rng.choice(nb, k, replace=False))
    return np.concatenate([np.arange(n_lo + b * blk, n_lo + (b + 1) * blk) for b in pick])


def run_part3(quick: bool = False) -> dict:
    t0 = time.time()
    y, cx, ce, sp = load_series()
    ns = len(y)
    base = MOXArray(_g0_init(y, cx, ce)); base.load_state_dict(torch.load(ANALYSIS / "p1_base.pt")); base.eval()
    for p in base.parameters(): p.requires_grad_(False)
    ym, ys = y[I0:I1].mean(0), y[I0:I1].std(0)
    Xw = torch.tensor(_windows((y - ym) / ys), dtype=torch.float32)
    Y = torch.tensor(y, dtype=torch.float32)
    ydot = np.stack([sp_.sg_filter(y[:, i], 5, 2, 1) for i in range(y.shape[1])], 1)      # turunan SG (Bagian 1.4)
    sig = ydot[I0:I1].std(0)
    Yd = torch.tensor(ydot / sig, dtype=torch.float32)                                     # residual ternormalisasi
    sig_t = torch.tensor(sig, dtype=torch.float32)
    tgt = torch.tensor(np.stack([cx, ce], 1), dtype=torch.float32)                         # c_chamber ternormalisasi
    n_val0 = I0 + int((1 - VAL_FRAC) * (I1 - I0))
    tr_rng = (I0 + H, n_val0)
    val_idx = torch.arange(n_val0, I1)
    te_idx = torch.arange(I1, ns - H)
    scale = np.array([SX, SE])

    def phys_res(c, idx):
        r = base.residual(torch.tensor(ydot, dtype=torch.float32)[idx], Y[idx], c[:, 0], c[:, 1])
        return r / sig_t

    def metrics(pred, idx):
        p = pred.detach().numpy() * scale
        t = tgt[idx].numpy() * scale
        rmse = np.sqrt(((p - t) ** 2).mean(0)); r2 = 1 - ((p - t) ** 2).sum(0) / ((t - t.mean(0)) ** 2).sum(0)
        lag = []
        for g in range(2):
            lg, r = sp_.xcorr_fft(t[:, g], p[:, g], 60); lag.append(int(lg[np.argmax(r)]))
        return rmse, r2, lag

    fracs, lams, seeds = (1.0, 0.1, 0.03), (0.0, 1e-3, 1e-2, 1e-1, 1.0), (2026, 2027, 2028)
    steps = 150 if quick else 1500
    out: dict = {"setup": {"H": H, "window_s": 2 * H + 1, "hidden": 64, "steps": steps, "val_range_s": [int(n_val0), I1],
                           "test_range_s": [I1, int(ns)], "residual_norm": "r_i / std(ydot_i) di rentang latih",
                           "residual_evaluated_on": "masukan rentang latih saja (bukan masukan uji)",
                           "truth": f"c_chamber = chamber_response(set point, tau_c=12 s, tunda {model_delays()[0]}/{model_delays()[1]} s, dari rentang latih)"}}
    grid_pred = {}
    for fr in fracs:
        for lam in lams:
            R = {"rmse": [], "r2": [], "lag": [], "val": []}
            for sd in seeds:
                torch.manual_seed(sd); rng = np.random.default_rng(sd)
                lab = torch.tensor(_blocks(*tr_rng, fr, rng))
                allr = torch.arange(*tr_rng)
                net = Estimator(Xw.shape[1]); opt = torch.optim.Adam(net.parameters(), lr=3e-3, weight_decay=1e-5)
                best, bstate = 1e9, None
                for s in range(steps):
                    bl = lab[torch.randint(len(lab), (256,))]
                    loss = ((net(Xw[bl]) - tgt[bl]) ** 2).mean()
                    if lam > 0:
                        br = allr[torch.randint(len(allr), (256,))]
                        loss = loss + lam * (phys_res(net(Xw[br]), br) ** 2).mean()
                    opt.zero_grad(); loss.backward(); opt.step()
                    if s % 25 == 0 or s == steps - 1:
                        with torch.no_grad():
                            v = float(((net(Xw[val_idx]) - tgt[val_idx]) ** 2).mean())
                        if v < best:
                            best, bstate = v, {k: x.clone() for k, x in net.state_dict().items()}
                net.load_state_dict(bstate)
                with torch.no_grad():
                    pt = net(Xw[te_idx])
                rm, r2, lag = metrics(pt, te_idx)
                R["rmse"].append(rm); R["r2"].append(r2); R["lag"].append(lag); R["val"].append(best)
                if sd == 2026 and fr == 0.03:
                    grid_pred[lam] = pt.numpy() * scale
            key = f"{fr}_{lam}"
            out[key] = {"rmse_ppm": np.mean(R["rmse"], 0).tolist(), "rmse_ppm_std": np.std(R["rmse"], 0).tolist(),
                        "r2": np.mean(R["r2"], 0).tolist(), "r2_std": np.std(R["r2"], 0).tolist(),
                        "lag_s": np.mean(R["lag"], 0).tolist(), "val_mse": float(np.mean(R["val"])), "seeds": list(seeds)}
            print(key, [round(v, 2) for v in out[key]["rmse_ppm"]], round(time.time() - t0), flush=True)
    # baseline (a): inversi fisika titik demi titik, tanpa jaringan
    c = torch.full((len(te_idx), 2), 0.3).requires_grad_(True)
    opt = torch.optim.Adam([c], lr=0.05)
    for s in range(300 if quick else 1500):
        cc = F.softplus(c); loss = (phys_res(cc, te_idx) ** 2).sum(1).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    rm, r2, lag = metrics(F.softplus(c), te_idx)
    out["physics_only"] = {"rmse_ppm": rm.tolist(), "r2": r2.tolist(), "lag_s": lag, "seeds": []}
    # data untuk figur
    tt = tgt[te_idx].numpy() * scale
    # jendela figur: 1200 s di rentang uji dengan variasi set point etilena (ternormalisasi) + CO terbesar
    starts = np.arange(0, len(tt) - 1200, 100)
    score = [tt[a:a + 1200, 1].std() / tt[:, 1].std() + tt[a:a + 1200, 0].std() / tt[:, 0].std() for a in starts]
    a0 = int(starts[int(np.argmax(score))]); w = slice(a0, a0 + 1200)
    out['setup']['figure_window_start_s'] = int(I1 + a0)
    cols = [np.arange(1200), tt[w, 0], tt[w, 1]]
    for lam in lams: cols += [grid_pred[lam][w, 0], grid_pred[lam][w, 1]]
    np.savetxt(GPDATA / "p2_est.dat", np.column_stack(cols), fmt="%.6g",
               header="t_s co_true ce_true " + " ".join(f"co_l{l} ce_l{l}" for l in lams))
    for gi, nm in ((0, "co"), (1, "ce")):
        M = np.array([[out[f"{fr}_{lam}"]["rmse_ppm"][gi] for lam in lams] for fr in fracs])
        np.savetxt(GPDATA / f"p2_heat_{nm}.dat", M, fmt="%.5g")
    out["runtime_s"] = time.time() - t0
    (ANALYSIS / "part3_results.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    which = sys.argv[1]
    q = "--quick" in sys.argv
    r = run_part2(q) if which == "2" else run_part3(q)
    print({k: v for k, v in r.items() if k not in ("loss_log",)} if which == "2" else "done", flush=True)
