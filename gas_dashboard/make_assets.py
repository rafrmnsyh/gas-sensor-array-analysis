"""Bangun aset laporan/PPT dari results/benchmark.json + engine (pipeline sama): data GNUPlot, figur PDF/PNG, tabel & makro LaTeX."""
import os, sys, json, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
sys.path.insert(0, HERE)
import engine
OUT = "results"; GP = os.path.join(OUT, "gp"); FIG = os.path.join(OUT, "figures"); TAB = os.path.join(OUT, "tables")
for d in (GP, FIG, TAB): os.makedirs(d, exist_ok=True)
B = json.load(open(os.path.join(OUT, "benchmark.json"), encoding="utf-8"))
rows = B["rows"]; P = B["params"]
DS = [("uci322", "UCI 322"), ("uci308", "UCI 308"), ("uci270", "UCI 270")]
MODELS = ["rf", "knn", "svm", "linear"]
tex = lambda s: s.replace("_", r"\_").replace("%", r"\%")

# ---- 1. data figur ringkasan: tiap dataset, target utama, RF (pipeline default sama)
macros = {}
for key, name in DS:
    meta = json.load(open(f"cache/{key}.json", encoding="utf-8"))
    tg = meta["default_target"]
    p = dict(engine.DEFAULT, cmd="run", dataset=key, target=tg, sensors=meta["sensors"], model="rf", hp=100, group=next(iter(meta["groups"])))
    # sampel contoh: sampel dengan target median agar tidak memilih keadaan ekstrem/awal
    y = np.array(meta["targets"][tg]["values"]); p["sample"] = int(np.argsort(y)[len(y) * 3 // 4])
    r = engine.cmd_run(p)
    sig = np.array(r["signal"]["proc"]).T          # (L, C)
    with open(f"{GP}/{key}_sig.dat", "w") as f:
        for i, row in enumerate(sig): f.write(f"{i if meta['time_axis'] else i + 1} " + " ".join(f"{v:.6g}" for v in row) + "\n")
    with open(f"{GP}/{key}_pca.dat", "w") as f:
        for s, c in zip(r["pca"]["scores"], r["pca"]["color"]): f.write(f"{s[0]:.6g} {s[1]:.6g} {c:.6g}\n")
    m = r["model"]
    sc = np.array(r["pca"]["scores"])[:, :2]
    lo, hi = np.percentile(sc, 1, 0), np.percentile(sc, 99, 0); pad = 0.1 * (hi - lo)
    rng = f"set xrange [{lo[0]-pad[0]:.4g}:{hi[0]+pad[0]:.4g}]; set yrange [{lo[1]-pad[1]:.4g}:{hi[1]+pad[1]:.4g}]"
    with open(f"{GP}/{key}_pred.dat", "w") as f:
        for a, b in zip(m["true"], m["pred"]): f.write(f"{a:.6g} {b:.6g}\n")
    macros[key] = dict(rng=rng, ta=meta['time_axis'], var1=r["pca"]["var"][0] * 100, var2=r["pca"]["var"][1] * 100, nc=len(r["sensors"]), sample=r["signal"]["index"],
                       xlabel=meta["xlabel"], target=tg, r2=m["r2"], rmse=m["rmse"], mae=m["mae"], dummy=m["dummy_rmse"], L=meta["shape"][1], n=meta["shape"][0])

gp = ["set terminal pdfcairo size 17cm,17cm font 'Helvetica,8' enhanced", f"set output '{FIG}/fig_overview.pdf'", "set encoding utf8",
      "set grid lw 0.4 lc rgb '#cccccc'; set key off", "set multiplot layout 3,3 margins 0.07,0.98,0.07,0.95 spacing 0.14,0.11"]
for key, name in DS:
    M = macros[key]
    gp += [f"set title '{name}: sinyal terproses (sampel {M['sample']})'; set xlabel '{M['xlabel']}'; set ylabel 'respons (satuan sensor)'",
           ("set yrange [*:*]; " + (f"set ylabel 'respons (satuan sensor)'; plot for [c=2:{M['nc'] + 1}] '{GP}/{key}_sig.dat' u 1:c w l lw 0.8 notitle" if M['ta'] else f"set ylabel 'asinh(respons)'; plot for [c=2:{M['nc'] + 1}] '{GP}/{key}_sig.dat' u 1:(asinh(column(c))) w lp pt 7 ps 0.3 lw 0.8 notitle")),
           f"set title '{name}: PCA (PC1 {M['var1']:.0f}%, PC2 {M['var2']:.0f}%)'; set xlabel 'PC1'; set ylabel 'PC2'; set palette defined (0 '#0072B2', 1 '#D55E00'); set cbrange [*:*]; set cblabel 'target' offset 0,0",
           M['rng'], f"plot '{GP}/{key}_pca.dat' u 1:2:3 w p pt 7 ps 0.35 lc palette notitle; set autoscale xy",
           f"set title '{name}: {M['target']} (CV grup, RF)'; set xlabel 'aktual'; set ylabel 'prediksi'; unset colorbox",
           f"plot '{GP}/{key}_pred.dat' u 1:2 w p pt 7 ps 0.3 lc rgb '#009E73' notitle, x w l lc rgb '#555555' dt 2 notitle; set colorbox"]
gp += ["unset multiplot"]
open(f"{GP}/fig_overview.gp", "w").write("\n".join(gp) + "\n")

# ---- 2. figur benchmark: skill regresi (1 - RMSE/RMSE_baseline) dan akurasi kelas, per model
SHORT = {'etilena (ppm)': 'C2H4', 'kelas gas (turunan)': 'kelas', 'kelas gas': 'kelas', 'konsentrasi (ppmv)': 'konsentrasi'}
groups = []   # (label, task, {model: value}, baseline)
for key, name in DS:
    for tg in dict.fromkeys(r["target"] for r in rows if r["dataset"] == key):
        rr = {r["model"]: r for r in rows if r["dataset"] == key and r["target"] == tg}
        t = rr["rf"]["task"]
        val = {m: (1 - rr[m]["rmse"] / rr[m]["dummy_rmse"]) if t == "reg" else rr[m]["acc"] for m in MODELS}
        groups.append((f"{name.split()[1]} {SHORT.get(tg, tg.split(' (')[0])}", t, val, rr["rf"]["dummy_acc"]))
with open(f"{GP}/bench.dat", "w") as f:
    f.write("label rf knn svm linear base\n")
    for lab, t, val, base in groups:
        f.write(f"\"{lab}\" " + " ".join(f"{max(val[m], -1):.4f}" for m in MODELS) + f" {base if t == 'cls' else 0:.4f}\n")
open(f"{GP}/fig_bench.gp", "w").write(f"""set terminal pdfcairo size 14cm,6.5cm font 'Helvetica,8'
set output '{FIG}/fig_bench.pdf'
set style data histogram; set style histogram cluster gap 1; set style fill solid 0.85 border -1; set boxwidth 0.9
set grid y lw 0.4 lc rgb '#cccccc'; set key top left font ',7' ; set xtics rotate by -35 font ',8'
set ylabel 'skill regresi | akurasi kelas'; set yrange [-1.05:1.05]
set arrow from graph 0,first 0 to graph 1,first 0 nohead lc rgb '#555555'
plot '{GP}/bench.dat' u 2:xtic(1) t 'RF' lc rgb '#0072B2', '' u 3 t 'kNN' lc rgb '#D55E00', '' u 4 t 'SVM' lc rgb '#009E73', '' u 5 t 'Linear' lc rgb '#E69F00'
""")
for g in ("fig_overview", "fig_bench"):
    r = subprocess.run(["gnuplot", f"{GP}/{g}.gp"], capture_output=True, text=True)
    assert r.returncode == 0 and os.path.exists(f"{FIG}/{g}.pdf"), r.stderr
    print(g, "OK")

# ---- 3. tabel LaTeX
def fmt(r):
    return (f"{r['rmse']:.3g} & {r['dummy_rmse']:.3g} & {r['r2']:.2f}" if r["task"] == "reg" else f"{r['acc']:.3f} & {r['dummy_acc']:.3f} & {r['f1']:.2f}")
L = [r"\begin{tabular}{llrlrrr}", r"\toprule Dataset & Target & $N$ & Model & RMSE/Acc & Baseline & $R^2$/F1 \\ \midrule"]
last = None
for key, name in DS:
    for tg in dict.fromkeys(r["target"] for r in rows if r["dataset"] == key):
        for m in MODELS:
            r = next(x for x in rows if x["dataset"] == key and x["target"] == tg and x["model"] == m)
            L.append(f"{name if last != (key, tg) and tg == next(x['target'] for x in rows if x['dataset'] == key) else ''} & {tex(tg) if last != (key, tg) else ''} & {r['n'] if last != (key, tg) else ''} & {m} & {fmt(r)} \\\\")
            last = (key, tg)
        L.append(r"\midrule")
L[-1] = r"\bottomrule"; L.append(r"\end{tabular}")
open(f"{TAB}/bench.tex", "w", encoding="utf-8").write("\n".join(L) + "\n")

D = [r"\begin{tabular}{lrrrrl}", r"\toprule Dataset & $N$ & $L$ & Sensor & Fitur & Grup CV \\ \midrule"]
for key, name in DS:
    meta = json.load(open(f"cache/{key}.json", encoding="utf-8")); r = next(x for x in rows if x["dataset"] == key)
    D.append(f"{name} & {r['n']} & {meta['shape'][1]} & {r['n_sensors']} & {r['n_features']} & {tex(next(iter(meta['groups'])))} ({len(set(next(iter(meta['groups'].values()))))}) \\\\")
D += [r"\bottomrule", r"\end{tabular}"]
open(f"{TAB}/data.tex", "w", encoding="utf-8").write("\n".join(D) + "\n")

# ---- 4. makro angka (+ PINN 322 dari repo EAS, bukan dihitung ulang)
q = json.load(open(os.path.join(os.path.dirname(HERE), "results", "analysis", "part3_results.json")))
N = []
add = lambda k, v: N.append(f"\\newcommand{{\\{k}}}{{{v}}}")
add("PinnCOFull", f"{q['1.0_0.0']['rmse_ppm'][0]:.1f}"); add("PinnEthThreeNone", f"{q['0.03_0.0']['rmse_ppm'][1]:.2f}"); add("PinnEthThreeLam", f"{q['0.03_0.001']['rmse_ppm'][1]:.2f}")
for key, name in DS:
    M = macros[key]; k = {"uci322": "UA", "uci308": "UB", "uci270": "UC"}[key]
    add(f"Rmse{k}", f"{M['rmse']:.3g}"); add(f"Dummy{k}", f"{M['dummy']:.3g}"); add(f"Rsq{k}", f"{M['r2']:.2f}"); add(f"Pcaone{k}", f"{M['var1']:.0f}"); add(f"Ntot{k}", str(M["n"]))
open(f"{TAB}/numbers.tex", "w", encoding="utf-8").write("\n".join(N) + "\n")
print(macros); print("\n".join(N))
