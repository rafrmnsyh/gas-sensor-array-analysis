"""Ekspor data GNUPlot dan tabel LaTeX dari hasil aktual (semua angka dibaca dari JSON/NPZ, tidak diketik manual)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocessing as pp  # noqa: E402
from config import ANALYSIS, DATASET, GPDATA, TABLES  # noqa: E402
from feature_extraction import TYPES  # noqa: E402


def gp_overview() -> None:
    d = np.load(pp.build_1hz_cache(DATASET))
    t, sp, S = d["t"], d["sp"], d["S"]
    s = slice(None, None, 5)
    np.savetxt(GPDATA / "overview.dat", np.column_stack([t[s] / 3600, sp[s, 0], sp[s, 1] * 25, S[s, 0] / 1e3, S[s, 3] / 1e3, S[s, 4] / 1e3, S[s, 8] / 1e3, S[s, 1] / 1e3]),
               header="t_h co e25 ch1 ch4 ch5 ch9 ch2", fmt="%.6g")
    a, b = 14000, 15200
    sc = lambda x: (x - x.min()) / np.ptp(x) * 0.65 + 0.35
    np.savetxt(GPDATA / "zoom.dat", np.column_stack([t[a:b] - a, sp[a:b, 0], sp[a:b, 1] * 25, sc(S[a:b, 0]), sc(S[a:b, 4])]),
               header="t co e25 ch1s ch5s", fmt="%.6g")


def th(n) -> str:
    return f"{n:,}".replace(",", chr(92) + ",")


def _f(x, n=2): return f"{x:.{n}f}"


def tables() -> None:
    p1 = json.loads((ANALYSIS / "part1_metrics.json").read_text())
    p2 = json.loads((ANALYSIS / "part2_metrics.json").read_text())
    # Tabel sensor: tau dari 1.5, P1, R2
    st = p1["step"]["per_sensor"]
    rows = []
    for i, c in enumerate(p2["channels"]):
        s = st[f"ch{c}"]
        rows.append(f"{c} & {TYPES[c-1][3:]} & {_f(s['tau_up_median'],1)} & {_f(s['tau_down_median'],1)} & {_f(s['delay_median'],0)} & "
                    f"{_f(p2['tau_up'][i],1)} & {_f(p2['tau_down'][i],1)} & {_f(p2['beta'][i])} & {_f(p2['r2_train'][i])} & {_f(p2['r2_test'][i])} \\\\")
    (TABLES / "tbl_sensors.tex").write_text(
        "\\begin{tabular}{@{}cc rrr rrr rr@{}}\\toprule\n"
        " & & \\multicolumn{3}{c}{Bagian 1.5 (median)} & \\multicolumn{3}{c}{Bagian 2 (P1)} & \\multicolumn{2}{c}{$R^2$}\\\\\n"
        "\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}\\cmidrule(l){9-10}\n"
        "ch & TGS & $\\tau^+$ & $\\tau^-$ & $t_d$ & $\\tau^+$ & $\\tau^-$ & $\\beta$ & latih & uji \\\\\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")
    ab = p2["ablation"]
    names = [("asymmetric_base", "Dasar ($W{=}60$)"), ("symmetric", "(a) $\\tau$ simetris"),
             ("no_chamber", "(b) tanpa chamber")] + [(("W", w), f"(c) $W{{=}}{w}$") for w in ("30", "120")]
    r = []
    for k, lab in names:
        v = ab[k] if isinstance(k, str) else ab["W"][k[1]]
        r.append(f"{lab} & {_f(v['r2_train_median'])} & {_f(v['r2_test_median'])} & {_f(v['r2_test_mean'])} & {_f(v['r2_test_min'])} \\\\")
    (TABLES / "tbl_ablation.tex").write_text("\\begin{tabular}{@{}lrrrr@{}}\\toprule\nKonfigurasi & latih med. & uji med. & uji rerata & uji min. \\\\\\midrule\n"
                                              + "\n".join(r) + "\n\\bottomrule\\end{tabular}\n")
    # kualitas data
    ts = p1["timestamps"]
    (TABLES / "tbl_quality.tex").write_text(
        "\\begin{tabular}{@{}lr@{}}\\toprule\nTemuan & Nilai \\\\\\midrule\n"
        f"Baris data & {th(ts['n_samples'])} \\\\\nCap waktu duplikat ($\\Delta t=0$) & {th(ts['dup_stamps'])} \\\\\n"
        f"Cap waktu terlewat (grid 10 ms) & {th(ts['skipped_stamps'])} \\\\\nSelisih 0.02 s & {th(ts['n_dt_0.02'])} \\\\\n"
        f"Celah $>$0.02 s (maks. {ts['max_gap_s']} s) & {ts['n_gaps_gt_0.02']} \\\\\nTitik grid 100 Hz & {th(p1['grid_points_100Hz'])} \\\\\n"
        "\\bottomrule\\end{tabular}\n")
    # PSD
    r = [f"ch{c[2:]} & {_f(v['f99_Hz'],3)} & {_f(100*v['power_frac_below_0.05Hz'],2)} & {_f(v['line_Hz'],2)} & {_f(v['line_to_floor_ratio'],1)} \\\\"
         for c, v in p1["psd"].items()]
    (TABLES / "tbl_psd.tex").write_text("\\begin{tabular}{@{}lrrrr@{}}\\toprule\nKanal & $f_{99\\%}$ (Hz) & daya $<$0.05 Hz (\\%) & garis (Hz) & rasio garis/lantai \\\\\\midrule\n"
                                         + "\n".join(r) + "\n\\bottomrule\\end{tabular}\n")
    # SG
    m = p1["sg_vs_fd"]["methods"]
    lab = {"central_diff": "beda hingga pusat", "SG w=5": "SG, $w=5$", "SG w=11": "SG, $w=11$", "SG w=21": "SG, $w=21$"}
    r = [f"{lab[k]} & {v['noise_std_per_s_median']*1e4:.2f} & {v['step_peak_per_s_median']*1e3:.2f} & {v['snr']:.1f} \\\\" for k, v in m.items()]
    (TABLES / "tbl_sg.tex").write_text("\\begin{tabular}{@{}lrrr@{}}\\toprule\nPenaksir & derau ($10^{-4}$ s$^{-1}$) & puncak tangga ($10^{-3}$ s$^{-1}$) & rasio \\\\\\midrule\n"
                                        + "\n".join(r) + "\n\\bottomrule\\end{tabular}\n")
    p3f = ANALYSIS / "part3_results.json"
    if p3f.exists():
        p3 = json.loads(p3f.read_text())
        r = []
        for fr in ("1.0", "0.1", "0.03"):
            for lam in ("0.0", "0.001", "0.01", "0.1", "1.0"):
                v = p3[f"{fr}_{lam}"]
                r.append(f"{fr if lam=='0.0' else ''} & {lam} & {v['rmse_ppm'][0]:.1f}$\\pm${v['rmse_ppm_std'][0]:.1f} & {v['rmse_ppm'][1]:.2f}$\\pm${v['rmse_ppm_std'][1]:.2f} & "
                         f"{v['r2'][0]:.2f} & {v['r2'][1]:.2f} & {v['lag_s'][0]:.0f}/{v['lag_s'][1]:.0f} \\\\")
            r.append("\\midrule")
        po = p3["physics_only"]
        r.append(f"\\multicolumn{{2}}{{l}}{{fisika saja}} & {po['rmse_ppm'][0]:.1f} & {po['rmse_ppm'][1]:.2f} & {po['r2'][0]:.2f} & {po['r2'][1]:.2f} & {po['lag_s'][0]}/{po['lag_s'][1]} \\\\")
        (TABLES / "tbl_part3.tex").write_text("\\begin{tabular}{@{}rrrrrrc@{}}\\toprule\nFraksi & $\\lambda$ & RMSE CO (ppm) & RMSE C$_2$H$_4$ (ppm) & $R^2$ CO & $R^2$ C$_2$H$_4$ & lag (s)\\\\\\midrule\n"
                                              + "\n".join(r) + "\n\\bottomrule\\end{tabular}\n")


def features_tex() -> None:
    import csv
    for n, lab in (("ethylene_CO", "co"), ("ethylene_methane", "me")):
        rows = list(csv.DictReader(open(TABLES / f"features_{n}.csv")))
        r = [f"{x['channel']} & {x['type'][3:]} & {float(x['mean']):.0f} & {float(x['median']):.0f} & {float(x['std']):.0f} & {float(x['rms']):.0f} & "
             f"{float(x['min']):.0f} & {float(x['max']):.0f} & {float(x['p2p']):.0f} & {float(x['skew']):.2f} & {float(x['kurt']):.1f} \\\\" for x in rows]
        (TABLES / f"tbl_features_{lab}.tex").write_text("\\begin{tabular}{@{}cc rrrr rrr rr@{}}\\toprule\nch & TGS & rerata & median & $\\sigma$ & RMS & min & maks & p2p & skew & kurt \\\\\\midrule\n"
                                                         + "\n".join(r) + "\n\\bottomrule\\end{tabular}\n")


def split_part3() -> None:
    """part3_results.json mengikuti Lampiran A (hanya kunci '<frac>_<lambda>' dan 'physics_only'); metadata dipisah."""
    f = ANALYSIS / "part3_results.json"
    d = json.loads(f.read_text())
    if "setup" in d:
        meta = {k: d.pop(k) for k in ("setup", "runtime_s") if k in d}
        (ANALYSIS / "part3_meta.json").write_text(json.dumps(meta, indent=1))
        f.write_text(json.dumps(d, indent=1))


def numbers() -> None:
    """Makro LaTeX untuk semua angka yang dikutip di teks laporan (dibaca dari JSON hasil)."""
    p1 = json.loads((ANALYSIS / "part1_metrics.json").read_text())
    p2 = json.loads((ANALYSIS / "part2_metrics.json").read_text())
    p3 = json.loads((ANALYSIS / "part3_results.json").read_text())
    p3m = json.loads((ANALYSIS / "part3_meta.json").read_text())
    dr = json.loads((ANALYSIS / "drift_diag.json").read_text())
    va = json.loads((ANALYSIS / "validation_uci322.json").read_text())["ethylene_CO"]
    vm = json.loads((ANALYSIS / "validation_uci322.json").read_text())["ethylene_methane"]
    M: dict[str, str] = {}
    ts = p1["timestamps"]
    M.update(NumRows=th(ts['n_samples']), NumDup=th(ts['dup_stamps']),
             NumSkip=th(ts['skipped_stamps']), NumGrid=th(p1['grid_points_100Hz']),
             NumIso=str(p1["step"]["n_isolated"]), NumEvents=str(p1["step"]["n_events_total"]),
             DurH=f"{va['duration_h']:.2f}", DurHM=f"{vm['duration_h']:.2f}",
             BadPct=f"{va['sensors']['ch2']['pct_le0']:.2f}", BadMax=th(round(va['sensors']['ch2']['max'])),
             BadMethPct=f"{vm['sensors']['ch2']['pct_le0']:.0f}",
             COmax=f"{va['concentration']['co_ppm']['max']:.2f}", CHmax=f"{vm['concentration']['methane_ppm']['max']:.2f}")
    for L, c in zip("ABC", (4, 5, 9)):
        v = p1["psd"][f"ch{c}"]
        M[f"FNN{L}"] = f"{v['f99_Hz']:.3f}"; M[f"PowBelow{L}"] = f"{100*v['power_frac_below_0.05Hz']:.2f}"
        M[f"LineHz{L}"] = f"{v['line_Hz']:.2f}"; M[f"LineRatio{L}"] = f"{v['line_to_floor_ratio']:.1f}"
    M["FNNMin"] = f"{min(v['f99_Hz'] for v in p1['psd'].values()):.3f}"; M["FNNMax"] = f"{max(v['f99_Hz'] for v in p1['psd'].values()):.3f}"
    M["PowMin"] = f"{100*min(v['power_frac_below_0.05Hz'] for v in p1['psd'].values()):.2f}"
    M["WelchErr"] = f"{max(v['welch_vs_scipy_max_rel_err'] for v in p1['psd'].values()):.1e}"
    M["DfWelch"] = f"{p1['psd']['ch4']['df_Hz']:.4f}"; M["NSeg"] = str(p1["psd"]["ch4"]["nseg"])
    a = p1["aliasing_ch5"]
    M.update(AliasHz=f"{a['line_alias_Hz_after_1Hz_sampling']:.3f}", AliasRMS=f"{a['naive_vs_filtered_rms']:.1f}", AliasMax=f"{a['naive_vs_filtered_max']:.1f}")
    s1, s2 = p1["fir"]["stage1"], p1["fir"]["stage2"]
    M.update(Taps=str(s1["taps"]), StopDB=f"{max(s1['stopband_max_dB'], s2['stopband_max_dB']):.1f}".replace("-", "$-$"),
             Ripple=f"{max(s1['passband_ripple_dB'], s2['passband_ripple_dB']):.3f}", NyqDB=f"{s1['atten_at_new_nyquist_dB']:.1f}")
    d = p1["decimate_vs_scipy_ch5"]
    M.update(SciMax=f"{d['max_abs_err']:.2f}", SciRMS=f"{d['rms_err']:.3f}", SciRel=f"{100*d['max_rel_err_of_ptp']:.3f}", SciPtp=f"{d['signal_ptp']:.0f}")
    sg = p1["sg_vs_fd"]["methods"]
    for k, key in (("FD", "central_diff"), ("SGa", "SG w=5"), ("SGb", "SG w=11"), ("SGc", "SG w=21")):
        M[f"Noise{k}"] = f"{sg[key]['noise_std_per_s_median']*1e4:.2f}"; M[f"Snr{k}"] = f"{sg[key]['snr']:.1f}"
        M[f"Peak{k}"] = f"{sg[key]['step_peak_per_s_median']*1e3:.2f}"
    M["PeakRatio"] = f"{100*sg['SG w=21']['step_peak_per_s_median']/sg['central_diff']['step_peak_per_s_median']:.0f}"
    M["NoiseRatio"] = f"{sg['central_diff']['noise_std_per_s_median']/sg['SG w=21']['noise_std_per_s_median']:.1f}"
    M["NQuiet"] = str(p1["sg_vs_fd"]["n_quiet_windows"])
    M.update(DelayCO=f"{p1['delay_by_gas_s']['CO']:.0f}", DelayEth=f"{p1['delay_by_gas_s']['C2H4']:.0f}",
             TauFitCO=f"{p1['tau_by_gas_s']['CO']:.1f}", TauFitEth=f"{p1['tau_by_gas_s']['C2H4']:.1f}")
    lc = [v["CO"]["lag_s"] for v in p1["xcorr_derivative"].values()]; le = [v["C2H4"]["lag_s"] for v in p1["xcorr_derivative"].values()]
    M.update(LagCOmed=f"{np.median(lc):.0f}", LagEthmed=f"{np.median(le):.0f}", LagCOmin=str(min(lc)), LagCOmax=str(max(lc)), LagEthmin=str(min(le)), LagEthmax=str(max(le)))
    st = p1["step"]["per_sensor"]
    tu = [v["tau_up_median"] for v in st.values()]; td = [v["tau_down_median"] for v in st.values()]
    M.update(TauUpMin=f"{min(tu):.1f}", TauUpMax=f"{max(tu):.1f}", TauDnMin=f"{min(td):.1f}", TauDnMax=f"{max(td):.1f}",
             DelayMin=f"{min(v['delay_median'] for v in st.values()):.0f}", DelayMax=f"{max(v['delay_median'] for v in st.values()):.0f}")
    dt_tr = p1["delay_by_gas_train_only_s"]
    M.update(DelayCOtr=f"{dt_tr['CO']:.0f}", DelayEthtr=f"{dt_tr['C2H4']:.0f}", ModelDelayCO=str(p2["delays_s"]["CO"]), ModelDelayEth=str(p2["delays_s"]["C2H4"]))
    ex = p1["step"]["example_ch5"]
    M.update(ExTau=f"{ex['tau']:.1f}", ExDelay=f"{ex['delay']:.0f}", ExRsq=f"{ex['R2']:.3f}")
    r2t, r2s = np.array(p2["r2_train"]), np.array(p2["r2_test"]); chs = p2["channels"]
    M.update(RtrMed=f"{np.median(r2t):.2f}", RteMed=f"{np.median(r2s):.2f}", RteMean=f"{r2s.mean():.2f}", NGood=str(len(chs)),
             NTestGtEight=str(int((r2s > 0.8).sum())), NTestLow=str(int((r2s < 0.5).sum())))
    M["LowList"] = ", ".join(f"ch{c}" for c, r in zip(chs, r2s) if r < 0.5)
    M["RteNine"] = f"{r2s[chs.index(9)]:.2f}".replace("-", "$-$"); M["RteTen"] = f"{r2s[chs.index(10)]:.2f}".replace("-", "$-$")
    M["RteThirt"] = f"{r2s[chs.index(13)]:.2f}"; M["RteFourt"] = f"{r2s[chs.index(14)]:.2f}"
    M["TauNineUp"] = f"{p2['tau_up'][chs.index(9)]:.0f}"; M["TauNineDn"] = f"{p2['tau_down'][chs.index(9)]:.0f}"
    ab = p2["ablation"]
    M.update(AblBase=f"{ab['asymmetric_base']['r2_test_median']:.3f}", AblSym=f"{ab['symmetric']['r2_test_median']:.3f}",
             AblNoCh=f"{ab['no_chamber']['r2_test_median']:.3f}", AblWa=f"{ab['W']['30']['r2_test_median']:.3f}", AblWb=f"{ab['W']['120']['r2_test_median']:.3f}")
    sh, sd = dr["baseline_shift_train1_to_test2"], dr["std_lnG"]["test"]
    M.update(DriftNine=f"{sh['ch9']:+.2f}".replace("-", "$-$"), DriftTen=f"{sh['ch10']:+.2f}".replace("-", "$-$"),
             DriftThirt=f"{sh['ch13']:+.2f}".replace("-", "$-$"), DriftFourt=f"{sh['ch14']:+.2f}".replace("-", "$-$"),
             StdNine=f"{sd['ch9']:.2f}", StdThirt=f"{sd['ch13']:.2f}", DriftFive=f"{sh['ch5']:+.2f}".replace("-", "$-$"))
    def g(fr, lam, key, i, nd=2): return f"{p3[f'{fr}_{lam}'][key][i]:.{nd}f}".replace("-", "$-$")
    for tag, fr in (("F", "1.0"), ("T", "0.1"), ("S", "0.03")):
        for lam, ln in (("0.0", "Z"), ("0.001", "A"), ("1.0", "O")):
            M[f"RmseCO{tag}{ln}"] = g(fr, lam, "rmse_ppm", 0, 1); M[f"RmseEth{tag}{ln}"] = g(fr, lam, "rmse_ppm", 1)
            M[f"RsqCO{tag}{ln}"] = g(fr, lam, "r2", 0); M[f"RsqEth{tag}{ln}"] = g(fr, lam, "r2", 1)
    def sg(x, nd=1): return f"{x:+.{nd}f}".replace("-", "$-$")
    for tag, fr in (("F", "1.0"), ("T", "0.1"), ("S", "0.03")):
        for lam, ln in (("0.0", "Z"), ("0.001", "A"), ("0.1", "M"), ("1.0", "O")):
            M[f"LagCO{tag}{ln}"] = sg(p3[f"{fr}_{lam}"]["lag_s"][0]); M[f"LagEth{tag}{ln}"] = sg(p3[f"{fr}_{lam}"]["lag_s"][1])
    lamfmt = {"0.0": "0", "0.001": "$10^{-3}$", "0.01": "$10^{-2}$", "0.1": "$10^{-1}$", "1.0": "1"}
    for tag, fr in (("F", "1.0"), ("T", "0.1"), ("S", "0.03")):
        bl = min(lamfmt, key=lambda l: p3[f"{fr}_{l}"]["val_mse"])
        M[f"ValLam{tag}"] = lamfmt[bl]; M[f"ValRmseCO{tag}"] = f"{p3[f'{fr}_{bl}']['rmse_ppm'][0]:.1f}"; M[f"ValRmseEth{tag}"] = f"{p3[f'{fr}_{bl}']['rmse_ppm'][1]:.2f}"
        M[f"ValMse{tag}"] = f"{p3[f'{fr}_{bl}']['val_mse']:.4f}"; M[f"ValMseZero{tag}"] = f"{p3[f'{fr}_0.0']['val_mse']:.4f}"
    po = p3["physics_only"]
    M.update(PhysCO=f"{po['rmse_ppm'][0]:.1f}", PhysEth=f"{po['rmse_ppm'][1]:.2f}", PhysRsqCO=f"{po['r2'][0]:.2f}", PhysRsqEth=f"{po['r2'][1]:.2f}")
    sd_co = float(np.load(pp.build_1hz_cache(DATASET))["sp"][24000:, 0].std()); sd_e = float(np.load(pp.build_1hz_cache(DATASET))["sp"][24000:, 1].std())
    M.update(TestSdCO=f"{sd_co:.0f}", TestSdEth=f"{sd_e:.1f}", Steps=str(p3m["setup"]["steps"]), FigStart=str(p3m["setup"].get("figure_window_start_s", "")))
    (TABLES / "numbers.tex").write_text("% dibuat otomatis oleh src/export_results.py -- jangan diedit\n"
                                         + "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in M.items() if v != "") + "\n")


if __name__ == "__main__":
    gp_overview()
    if (ANALYSIS / "part3_results.json").exists():
        split_part3()
    features_tex()
    tables()
    numbers()
    print("ok")
