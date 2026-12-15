"""QA otomatis: skema JSON (Lampiran A), integritas data mentah (SHA-256), ketersediaan figur, referensi laporan. Cetak ringkas + simpan ke results/analysis/qa_checks.json"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "results" / "analysis"
out = {}

# 1. integritas data mentah
sums = (ROOT / "data/raw/uci322/SHA256SUMS.txt").read_text().split("\n")
raw = ROOT / "data/raw/uci322/gas+sensor+array+under+dynamic+gas+mixtures"
res = {}
for line in sums:
    if not line.strip():
        continue
    h, name = line.split(maxsplit=1)
    name = name.strip().lstrip("*")
    d = hashlib.sha256()
    with open(raw / name, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 24), b""):
            d.update(blk)
    res[name] = d.hexdigest() == h
out["raw_sha256_match"] = res

# 2. skema Lampiran A
p2 = json.loads((A / "part2_metrics.json").read_text())
need2 = {"channels", "r2_train", "r2_test", "tau_up", "tau_down", "beta", "ablation"}
out["part2_keys_ok"] = need2 <= set(p2) and {"symmetric", "no_chamber", "W"} <= set(p2["ablation"])
n = len(p2["channels"])
out["part2_lengths_ok"] = all(len(p2[k]) == n for k in ("r2_train", "r2_test", "tau_up", "tau_down", "beta"))
p3 = json.loads((A / "part3_results.json").read_text())
grid = [k for k in p3 if k != "physics_only"]
out["part3_grid_keys"] = len(grid)
out["part3_entry_ok"] = all({"rmse_ppm", "r2", "lag_s", "seeds"} <= set(p3[k]) and len(p3[k]["rmse_ppm"]) == 2 and p3[k]["seeds"] == [2026, 2027, 2028] for k in grid)
out["part3_physics_only"] = "physics_only" in p3 and {"rmse_ppm", "r2", "lag_s"} <= set(p3["physics_only"])
out["part3_no_extra_top_keys"] = set(p3) == set(grid) | {"physics_only"}
out["part1_metrics_exists"] = (A / "part1_metrics.json").exists()

# 3. figur dan skrip
figs = sorted((ROOT / "results/figures").glob("fig_*.pdf"))
gps = sorted((ROOT / "gnuplot").glob("fig_*.gp"))
out["n_gp_scripts"] = len(gps)
out["n_figures"] = len(figs)
out["every_gp_has_pdf"] = all((ROOT / "results/figures" / (g.stem + ".pdf")).exists() for g in gps)
out["matplotlib_used"] = any("matplotlib" in f.read_text(encoding="utf-8") for f in (ROOT / "src").glob("*.py") if f.name != "qa_checks.py")

# 4. laporan
log = (ROOT / "report/individual/main.log").read_text(errors="ignore")
out["latex_undefined_refs"] = len(re.findall(r"undefined", log))
out["latex_overfull_big"] = len([m for m in re.findall(r"Overfull \\hbox \((\d+\.?\d*)pt", log) if float(m) > 10])
import pymupdf
pdf = pymupdf.open(ROOT / "report/individual/main.pdf")
txt = " ".join(p.get_text() for p in pdf)
out["report_pages"] = len(pdf)
out["report_has_question_marks"] = "??" in txt
used = re.findall(r"\\cite\{([^}]*)\}", "".join(f.read_text(encoding="utf-8") for f in (ROOT / "report/individual/sections").glob("*.tex")))
keys = {k.strip() for g in used for k in g.split(",")}
bib = set(re.findall(r"@\w+\{([^,]+),", (ROOT / "report/individual/references.bib").read_text(encoding="utf-8")))
out["cited_keys_missing_in_bib"] = sorted(keys - bib)
out["bib_unused"] = sorted(bib - keys)
(A / "qa_checks.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
sys.exit(0)
