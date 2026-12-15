"""Bagian 1 (CPMK 1-3) untuk UCI 322 etilena-CO: grid, spektrum, desimasi, turunan SG, respons tangga."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import scipy.signal as ss   # hanya untuk VERIFIKASI

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocessing as pp  # noqa: E402
import signal_processing as sp_  # noqa: E402
from config import ANALYSIS, DATASET, FAULTY_CH_CO, GPDATA, T_TRAIN_END, T_WARMUP  # noqa: E402

GOOD = [c for c in range(1, 17) if c != FAULTY_CH_CO]


def _save(name: str, arr: np.ndarray, header: str) -> None:
    np.savetxt(GPDATA / name, arr, header=header, fmt="%.6g")


def part_1_1_to_1_3() -> dict:
    ft, fx = pp.build_raw_cache(DATASET)
    t = np.load(ft)
    X = np.load(fx, mmap_mode="r")
    out: dict = {"timestamps": pp.timestamp_report(t)}
    g = pp.UniformGrid(t)
    out["grid_points_100Hz"] = int(len(g.tg))

    # --- 1.2 Welch PSD, tiga kanal, segmen 1200 s dari t=14000 s ---
    a, b = int(14000 * 100), int(15200 * 100)
    NPS = 16384
    psd, f = {}, None
    ch_psd = [4, 5, 9]
    for c in ch_psd:
        x = g.sensor(np.asarray(X[:, 1 + c]))[a:b]
        f, p, nseg = sp_.welch_psd(x, 100.0, NPS)
        _, ps = ss.welch(x, 100.0, window="hann", nperseg=NPS, noverlap=NPS // 2, detrend="constant")
        ok = (ps > 0) & (f > 0)
        rel = float(np.max(np.abs(p[ok] - ps[ok]) / ps[ok]))
        f99 = sp_.freq_below_power(f, p, 0.99)
        cum = np.cumsum(p[1:]); frac005 = float(cum[np.searchsorted(f[1:], 0.05)] / cum[-1])
        hi = (f >= 30) & (f <= 50)
        k = np.argmax(p[hi]); f_line = float(f[hi][k])
        med = float(np.median(p[(f > 20) & (f < 30)]))
        psd[c] = p
        out.setdefault("psd", {})[f"ch{c}"] = {"f99_Hz": f99, "power_frac_below_0.05Hz": frac005,
            "line_Hz": f_line, "line_to_floor_ratio": float(p[hi][k] / med), "nseg": nseg,
            "df_Hz": float(f[1]), "welch_vs_scipy_max_rel_err": rel}
    _save("psd.dat", np.column_stack([f[1:]] + [psd[c][1:] for c in ch_psd]), "f_Hz " + " ".join(f"ch{c}" for c in ch_psd))

    # --- 1.3 FIR + desimasi dua tahap, respons magnitudo, banding scipy.decimate ---
    resp = {}
    for i, st in enumerate(pp.STAGES):
        h = pp.stage_taps(i)
        ff, db = sp_.freq_response(h, st["fs"])
        pb = float(np.max(np.abs(db[ff <= st["fp"]])))
        sb = float(np.max(db[ff >= st["fstop"]]))
        resp[f"stage{i+1}"] = {"taps": int(len(h)), "fs_Hz": st["fs"], "fp_Hz": st["fp"], "fstop_Hz": st["fstop"],
                               "passband_ripple_dB": pb, "stopband_max_dB": sb,
                               "atten_at_new_nyquist_dB": float(-db[np.searchsorted(ff, st["fs"] / st["m"] / 2)])}
        sel = ff <= st["fs"] / 2
        _save(f"firresp{i+1}.dat", np.column_stack([ff[sel], db[sel]]), "f_Hz mag_dB")
    out["fir"] = resp
    c = 5
    x100 = g.sensor(np.asarray(X[:, 1 + c]))
    x10, x1 = pp.decimate_chain(x100, with_x10=True)
    ref = ss.decimate(ss.decimate(x100, 10, ftype="fir", zero_phase=True), 10, ftype="fir", zero_phase=True)
    n = min(len(x1), len(ref)); sl = slice(300, n - 300)
    err = np.abs(x1[:n] - ref[:n])[sl]
    out["decimate_vs_scipy_ch5"] = {"max_abs_err": float(err.max()), "rms_err": float(np.sqrt((err ** 2).mean())),
                                    "signal_ptp": float(np.ptp(x1[sl])), "max_rel_err_of_ptp": float(err.max() / np.ptp(x1[sl]))}
    naive = x100[::100][:n]
    d = (naive - x1[:n])[1300:n - 300]
    out["aliasing_ch5"] = {"naive_vs_filtered_rms": float(np.sqrt((d ** 2).mean())),
                           "naive_vs_filtered_max": float(np.abs(d).max()),
                           "line_alias_Hz_after_1Hz_sampling": float(abs(((out["psd"]["ch5"]["line_Hz"] + 0.5) % 1) - 0.5))}
    # warm-up (15 menit pertama, 10 Hz)
    wu = np.column_stack([np.arange(9000) / 10.0] + [pp.decimate_chain(g.sensor(np.asarray(X[:, 1 + k])), True)[0][:9000] for k in (1, 5, 9, 13)])
    _save("warmup.dat", wu, "t_s ch1 ch5 ch9 ch13")
    out["warmup"] = {"neg_samples_first_900s_ch1": int((wu[:, 1] <= 0).sum()), "max_first_900s": [float(wu[:, i].max()) for i in range(1, 5)]}
    return out


def _events(sp: np.ndarray):
    ev = []
    for gi in (0, 1):
        for k in np.nonzero(np.diff(sp[:, gi]) != 0)[0] + 1:
            ev.append((int(k), gi, float(sp[k, gi] - sp[k - 1, gi])))
    ev.sort()
    return ev


def part_1_4_to_1_5() -> dict:
    d = np.load(pp.build_1hz_cache(DATASET))
    t, sp, S = d["t"], d["sp"], d["S"]
    out: dict = {}
    lnG = np.log(np.clip(S, 1e-3, None))
    ev = _events(sp)
    idx = np.array([e[0] for e in ev])

    # --- 1.4 turunan SG vs beda hingga: derau pada plateau tenang (set point tetap >=200 s, 100 s terakhir) ---
    quiet = []
    chg = np.zeros(len(t), bool); chg[idx] = True
    last = 0
    for k in list(idx) + [len(t)]:
        if k - last >= 200 and last > T_WARMUP:
            quiet.append((k - 100, k - 1))
        last = k
    est = {"central_diff": lambda y: (np.roll(y, -1) - np.roll(y, 1)) / 2,
           "SG w=5": lambda y: sp_.sg_filter(y, 2, 2, 1), "SG w=11": lambda y: sp_.sg_filter(y, 5, 2, 1),
           "SG w=21": lambda y: sp_.sg_filter(y, 10, 2, 1)}
    res = {}
    for name, fn in est.items():
        noise, peak = [], []
        for c in GOOD:
            dy = fn(lnG[:, c - 1])
            noise.append(np.median([dy[a:b].std() for a, b in quiet]))
            pk = [np.abs(dy[k:k + 60]).max() for k in idx if k > 1300 and k < len(t) - 100][:200]
            peak.append(np.median(pk))
        res[name] = {"noise_std_per_s_median": float(np.median(noise)), "step_peak_per_s_median": float(np.median(peak))}
    for v in res.values():
        v["snr"] = v["step_peak_per_s_median"] / v["noise_std_per_s_median"]
    out["sg_vs_fd"] = {"n_quiet_windows": len(quiet), "methods": res}
    seg = slice(14000, 14400)
    c5 = lnG[:, 4]
    _save("sgdemo.dat", np.column_stack([t[seg] - 14000, est["central_diff"](c5)[seg], est["SG w=5"](c5)[seg], est["SG w=21"](c5)[seg]]),
          "t_s fd sg5 sg21")

    # --- 1.5 respons tangga: transisi terisolasi, fit orde-1 + tunda ---
    iso = [j for j in range(1, len(idx) - 1) if idx[j] - idx[j - 1] >= 75 and idx[j + 1] - idx[j] >= 75
           and 1300 < idx[j] < len(t) - 100]
    out["step"] = {"n_events_total": len(ev), "n_isolated": len(iso)}
    rows = {c: {"tp": [], "tm": [], "td": []} for c in GOOD}
    tdg = {0: [], 1: []}
    tdg_tr = {0: [], 1: []}                  # hanya transisi di rentang latih (< T_TRAIN_END), untuk cek kebocoran uji
    fitlog = []
    for j in iso:
        k, gi, dsp = ev[j]
        if abs(dsp) < (40 if gi == 0 else 1.5):
            continue
        n_end = idx[j + 1]
        tt = np.arange(k - 10, min(n_end, k + 75)).astype(float)
        tt_rel = tt
        for c in GOOD:
            y = lnG[k - 10:k + len(tt) - 10, c - 1]
            y0 = y[:10].mean()
            td, tau, D, r2 = sp_.fit_step_first_order(tt_rel, y, float(k), y0)
            noise = y[:10].std()
            if r2 > 0.6 and abs(D) > 6 * max(noise, 1e-3) and 1.0 < tau < 190:
                (rows[c]["tp"] if D > 0 else rows[c]["tm"]).append(tau)
                rows[c]["td"].append(td)
                tdg[gi].append((td, tau))
                if k < T_TRAIN_END:
                    tdg_tr[gi].append((td, tau))
                if c == 5 and len(fitlog) < 40:
                    fitlog.append((k, gi, D, tau, td, r2))
    tab = {}
    for c in GOOD:
        r = rows[c]
        tab[f"ch{c}"] = {"tau_up_median": float(np.median(r["tp"])) if r["tp"] else None,
                         "tau_down_median": float(np.median(r["tm"])) if r["tm"] else None,
                         "delay_median": float(np.median(r["td"])) if r["td"] else None,
                         "n_up": len(r["tp"]), "n_down": len(r["tm"])}
    out["step"]["per_sensor"] = tab
    out["delay_by_gas_s"] = {"CO": float(np.median([a for a, _ in tdg[0]])), "C2H4": float(np.median([a for a, _ in tdg[1]]))}
    out["delay_by_gas_train_only_s"] = {"CO": float(np.median([a for a, _ in tdg_tr[0]])), "C2H4": float(np.median([a for a, _ in tdg_tr[1]])),
                                         "n_events_CO": len(tdg_tr[0]), "n_events_C2H4": len(tdg_tr[1])}
    out["tau_by_gas_s"] = {"CO": float(np.median([b for _, b in tdg[0]])), "C2H4": float(np.median([b for _, b in tdg[1]]))}
    # contoh fit untuk figur: ambil fit ch5 dengan D terbesar
    if fitlog:
        k, gi, D, tau, td, r2 = max(fitlog, key=lambda z: abs(z[2]) * z[5])
        tt = np.arange(k - 20, k + 90).astype(float)
        y = lnG[k - 20:k + 90, 4]; y0 = y[:20].mean()
        s = np.clip(tt - k - td, 0, None)
        mod = y0 + D * (1 - np.exp(-s / tau))
        _save("stepfit.dat", np.column_stack([tt - k, y, mod, sp[k - 20:k + 90, gi] / max(sp[:, gi].max(), 1)]), "t_s lnG_meas lnG_fit sp_norm")
        out["step"]["example_ch5"] = {"t_event_s": float(k), "gas": "CO" if gi == 0 else "ethylene", "D": D, "tau": tau, "delay": td, "R2": r2}
    # --- korelasi silang turunan (set point vs respons), per sensor & gas ---
    lo, hi = int(T_WARMUP), 24000
    xc = {}
    for c in GOOD:
        dy = sp_.sg_filter(lnG[:, c - 1], 5, 2, 1)[lo:hi]
        row = {}
        for gi, nm in ((0, "CO"), (1, "C2H4")):
            dsp_ = np.diff(sp[:, gi], prepend=sp[0, gi])[lo:hi]
            lags, r = sp_.xcorr_fft(dsp_, dy, 60)
            kmax = int(np.argmax(np.abs(r))); row[nm] = {"lag_s": int(lags[kmax]), "r": float(r[kmax])}
        xc[f"ch{c}"] = row
    out["xcorr_derivative"] = xc
    # nd untuk Bagian 2 = median tunda fit
    allt = [v["delay_median"] for v in tab.values() if v["delay_median"] is not None]
    out["delay_median_all_s"] = float(np.median(allt)) if allt else None
    return out


def run_part1() -> dict:
    r = {"channels_used": GOOD, "faulty_channel": FAULTY_CH_CO}
    r.update(part_1_1_to_1_3())
    r.update(part_1_4_to_1_5())
    (ANALYSIS / "part1_metrics.json").write_text(json.dumps(r, indent=1))
    return r


if __name__ == "__main__":
    r = run_part1()
    print(json.dumps({k: v for k, v in r.items() if k not in ("step", "xcorr_derivative")}, indent=1)[:6000])
    print(json.dumps(r["step"], indent=1)[:3500])
