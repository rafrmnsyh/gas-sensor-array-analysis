"""Bangun PPT dari template (ppt/template.pptx) + angka dari results/benchmark.json. Jalankan: python ppt/build_ppt.py"""
import json, os, subprocess, copy
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REPO = os.environ.get("REPO_URL", "github.com/rafrmnsyh/gas-sensor-array-analysis")
rows = json.load(open(os.path.join(ROOT, "results", "benchmark.json"), encoding="utf-8"))["rows"]
FIG = os.path.join(ROOT, "results", "figures")
for f in ("fig_overview", "fig_bench"):
    subprocess.run(["pdftoppm", "-r", "220", "-png", "-singlefile", f"{FIG}/{f}.pdf", f"{HERE}/{f}"], check=True)

def row(ds, tg, m): return next(r for r in rows if r["dataset"] == ds and r["target"] == tg and r["model"] == m)
def best(ds, tg):
    rr = [r for r in rows if r["dataset"] == ds and r["target"] == tg]
    return min(rr, key=lambda r: r["rmse"]) if rr[0]["task"] == "reg" else max(rr, key=lambda r: r["acc"])
f2 = lambda x: f"{x:.3g}".replace(".", ",")
f3 = lambda x: f"{x:.3f}".replace(".", ",")

c322 = row("uci322", "CO (ppm)", "rf"); k308 = row("uci308", "etanol (ppm)", "knn"); r270 = row("uci270", "konsentrasi (ppmv)", "rf")
cls = [r for r in rows if r["task"] == "cls"]
accmin, accmax = min(r["acc"] for r in cls), max(r["acc"] for r in cls)
bmin, bmax = min(r["dummy_acc"] for r in cls), max(r["dummy_acc"] for r in cls)
assert all(r["acc"] > r["dummy_acc"] for r in cls)
lin270 = row("uci270", "konsentrasi (ppmv)", "linear")
assert lin270["rmse"] > lin270["dummy_rmse"]

P = Presentation(os.path.join(HERE, "template.pptx"))
S = list(P.slides)

def shp(s, name): return next(x for x in s.shapes if x.name == name)
def drop(s, *names):
    for n in names:
        e = shp(s, n)._element; e.getparent().remove(e)
def settext(s, name, text, size=None):
    tf = shp(s, name).text_frame; p0 = tf.paragraphs[0]
    for p in tf.paragraphs[1:]: p._p.getparent().remove(p._p)
    for r in p0.runs[1:]: r._r.getparent().remove(r._r)
    p0.runs[0].text = text
    if size: p0.runs[0].font.size = Pt(size)
def clone(s, name, text, dy=0):
    src = shp(s, name); el = copy.deepcopy(src._element); src._element.getparent().append(el)
    new = s.shapes[-1]; new.top += Inches(dy)
    p0 = new.text_frame.paragraphs[0]
    for r in p0.runs[1:]: r._r.getparent().remove(r._r)
    p0.runs[0].text = text
    return new
W = RGBColor(255, 255, 255)
def box(s, l, t, w, h, text, size=14):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    b.fill.background(); b.line.color.rgb = W; b.line.width = Pt(1); b.shadow.inherit = False
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text; r.font.size = Pt(size); r.font.name = "Open Sauce"; r.font.color.rgb = W
def arrow(s, l, t, w=0.35, h=0.35, down=False):
    a = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW, Inches(l), Inches(t), Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = W; a.line.fill.background(); a.shadow.inherit = False

# 1 cover
s = S[0]
settext(s, "TextBox 11", "gas sensor array", 140)
drop(s, "Group 7", "Freeform 10")
settext(s, "TextBox 12", "EAS SPS")
settext(s, "TextBox 13", "UCI 322 · 308 · 270 — pengolahan seragam")
for k, nm in enumerate(["Tera Athena Kirana Mecca · 2042251102", "Irsyad Wiratama · 2042241094", "Mochamad Rafly Firmansyah · 2042241130"]):
    clone(s, "TextBox 13", nm, dy=-2.4 + 0.65 * k)
# 2 pendahuluan
s = S[1]
settext(s, "TextBox 24", "pendahuluan", 150)
settext(s, "TextBox 25", "Mengapa pipeline harus seragam")
settext(s, "TextBox 8", "Masalah – metode berbeda membuat hasil antar dataset tak sebanding.")
settext(s, "TextBox 9", "Data – UCI 322, 308, 270: larik 16 sensor MOX.")
settext(s, "TextBox 10", "Metode – satu pipeline, parameter dan protokol CV sama.")
settext(s, "TextBox 11", "Evaluasi – CV berkelompok 5-lipatan, baseline di tiap tugas.")
settext(s, "TextBox 12", "Keluaran – dasbor Rust, laporan IEEE, dan PPT ini.")
# 3 dataset
s = S[2]
settext(s, "TextBox 5", "tiga dataset gas")
settext(s, "TextBox 36", "Tiga sumber, satu skema")
settext(s, "TextBox 18", "Tensor X(N, L, C) seragam")
settext(s, "TextBox 8", "UCI 322 – 681 jendela 60 s, 15 sensor, campuran etilena–CO.")
settext(s, "TextBox 9", "UCI 308 – 58 eksperimen, 16 sensor, 250 titik, modulasi aliran.")
settext(s, "TextBox 10", "UCI 270 – 13.910 sampel, 10 batch, 16 sensor × 8 deskriptor.")
settext(s, "TextBox 11", "Target – konsentrasi (regresi) dan jenis gas (kelas).")
# template slide 5 -> pipeline
s = S[4]
drop(s, "Group 2")
settext(s, "TextBox 4", "pipeline seragam")
settext(s, "TextBox 39", "Satu urutan, semua dataset")
settext(s, "TextBox 41", "Parameter tetap")
settext(s, "TextBox 40", "Tidak ada penalaan pada data uji. UCI 270 melewati baseline & SG (bukan sinyal waktu).")
settext(s, "TextBox 7", "Penghalusan – Savitzky–Golay, jendela 11, orde 3.")
settext(s, "TextBox 8", "Fitur – 7 statistik per sensor, lalu PCA.")
settext(s, "TextBox 5", "Model – RF, kNN, SVM, linear; hiperparameter tetap.")
settext(s, "TextBox 6", "Validasi – CV berkelompok 5-lipatan, seed 2026.")
labels = ["Data\nX(N, L, C)", "Savitzky–\nGolay", "7 fitur\n× sensor", "PCA\n3 komponen", "RF · kNN\nSVM · linear", "CV grup\n5-lipatan"]
bw, gap, x0 = 2.4, 0.68, 1.1
for i, t in enumerate(labels):
    box(s, x0 + i * (bw + gap), 2.3, bw, 1.6, t, 16)
    if i < len(labels) - 1: arrow(s, x0 + i * (bw + gap) + bw + 0.14, 2.93)
# template slide 4 -> hasil
s = S[3]
drop(s, "Group 6")
settext(s, "TextBox 5", "hasil tiga dataset", 80)
settext(s, "TextBox 30", "Sinyal, PCA, prediksi (RF)")
settext(s, "TextBox 22", f"UCI 322 – CO: RF RMSE {f2(c322['rmse'])} ppm vs baseline {f2(c322['dummy_rmse'])} (R² {f2(c322['r2'])}).")
settext(s, "TextBox 23", f"UCI 308 – etanol: kNN {f2(k308['rmse'])} ppm vs {f2(k308['dummy_rmse'])}; hanya N = {k308['n']}.")
settext(s, "TextBox 20", f"UCI 270 – konsentrasi: RF {f2(r270['rmse'])} vs {f2(r270['dummy_rmse'])} ppmv; uji lintas batch.")
settext(s, "TextBox 21", f"Kelas gas – akurasi {f2(accmin)}–{f2(accmax)}; baseline {f2(bmin)}–{f2(bmax)}.")
s.shapes.add_picture(os.path.join(HERE, "fig_overview.png"), Inches(1.0), Inches(1.6), height=Inches(8.4))
# template slide 8 -> perbandingan
s = S[7]
drop(s, "Group 6")
settext(s, "TextBox 5", "perbandingan lintas dataset", 80)
settext(s, "TextBox 36", "Skill regresi = 1 − RMSE/RMSE baseline; akurasi untuk kelas.")
settext(s, "TextBox 35", "Tidak ada satu model terbaik untuk semua tugas.")
settext(s, "TextBox 20", "RF unggul di 308 aseton dan kelas gas.")
settext(s, "TextBox 21", "SVM terbaik di 322 etilena dan kelas turunan.")
settext(s, "TextBox 22", "Linear terbaik di 322 CO, tetapi gagal di 270 konsentrasi.")
settext(s, "TextBox 23", "Regresi 270 paling lemah: uji lintas batch (diduga drift).")
s.shapes.add_picture(os.path.join(HERE, "fig_bench.png"), Inches(1.1), Inches(5.8), width=Inches(9.0))
# template slide 7 -> tabel
s = S[6]
drop(s, "Group 3", "Group 6", "Group 8", "Group 10", "Group 12", "TextBox 14", "TextBox 15", "TextBox 16", "TextBox 17")
settext(s, "TextBox 2", "model terbaik per tugas", 90)
settext(s, "TextBox 35", "Hasil CV berkelompok 5-lipatan")
tasks = []
for ds, nm in (("uci322", "UCI 322"), ("uci308", "UCI 308"), ("uci270", "UCI 270")):
    for tg in dict.fromkeys(r["target"] for r in rows if r["dataset"] == ds): tasks.append((ds, nm, tg))
tb = s.shapes.add_table(len(tasks) + 1, 5, Inches(1.6), Inches(5.55), Inches(16.8), Inches(0.5 * (len(tasks) + 1))).table
data = [["Dataset", "Target", "Model terbaik", "Metrik", "Baseline"]]
for ds, nm, tg in tasks:
    b = best(ds, tg)
    data.append([nm, tg, b["model"].upper(), f"RMSE {f2(b['rmse'])}" if b["task"] == "reg" else f"akurasi {f3(b['acc'])}",
                 f2(b["dummy_rmse"]) if b["task"] == "reg" else f3(b["dummy_acc"])])
for i, rw in enumerate(data):
    for j, v in enumerate(rw):
        c = tb.cell(i, j); c.fill.solid()
        c.fill.fore_color.rgb = RGBColor(0x22, 0x22, 0x22) if i == 0 else (RGBColor(0x0A, 0x0A, 0x0E) if i % 2 else RGBColor(0x14, 0x14, 0x1A))
        c.text_frame.text = v; r = c.text_frame.paragraphs[0].runs[0]
        r.font.size = Pt(18); r.font.name = "Open Sauce"; r.font.color.rgb = W; r.font.bold = (i == 0)
        c.margin_top = c.margin_bottom = Inches(0.04)
# template slide 9 -> dasbor
s = S[8]
drop(s, "Group 3")
settext(s, "TextBox 2", "dasbor rust", 120)
settext(s, "TextBox 27", "egui + engine.py + GNUplot")
settext(s, "TextBox 5", "Tab – Sinyal, PCA, Model, Perbandingan, GNUplot.")
settext(s, "TextBox 6", "Parameter – dataset, target, sensor, fitur, model, grup CV.")
settext(s, "TextBox 7", "Uji – selftest lolos untuk 3 dataset + GNUplot.")
settext(s, "TextBox 8", "Benchmark – tombol menjalankan ulang 32 konfigurasi.")
lab = ["GUI Rust\n(egui / eframe)", "engine.py\nJSON stdin / stdout", "cache X(N, L, C)\n+ benchmark.json", "GNUplot\n.dat + .gp + PNG"]
for i, t in enumerate(lab):
    box(s, 1.1, 1.3 + i * 2.35, 6.6, 1.5, t, 16)
    if i < 3: arrow(s, 4.25, 2.85 + i * 2.35, 0.4, 0.55, down=True)
# template slide 6 -> keterbatasan
s = S[5]
settext(s, "TextBox 24", "keterbatasan", 130)
settext(s, "TextBox 28", "Baca hasil dengan hati-hati")
settext(s, "TextBox 25", "UCI 308 – hanya 58 sampel, satu seed.")
settext(s, "TextBox 26", "UCI 270 – deskriptor, bukan sinyal waktu; SG dilewati.")
settext(s, "TextBox 27", "Label kelas UCI 322 turunan dari set point.")
settext(s, "TextBox 29", f"Hiperparameter tetap, tidak dituning. Model linear lebih buruk dari baseline di UCI 270 (R² {f2(lin270['r2'])}). Angka PINN 322 memakai protokol lain.")
# template slide 10 -> kesimpulan
s = S[9]
settext(s, "TextBox 4", "kesimpulan", 150)
settext(s, "TextBox 5", "Satu pipeline dan satu protokol CV berlaku untuk 3 dataset.")
settext(s, "TextBox 6", "Semua model mengalahkan baseline pada klasifikasi.")
settext(s, "TextBox 8", "Regresi bergantung dataset; UCI 270 (drift) paling sulit.")
settext(s, "TextBox 7", "Berikutnya: nested CV, lebih banyak seed, PINN.")
settext(s, "TextBox 23", REPO, 11)

lst = P.slides._sldIdLst; ids = list(lst)
for e in ids: lst.remove(e)
for i in (0, 1, 2, 4, 3, 7, 6, 8, 5, 9): lst.append(ids[i])
out = os.path.join(HERE, "Presentasi_Gas_Sensor_UCI322_308_270.pptx")
P.save(out); print("saved", out)
