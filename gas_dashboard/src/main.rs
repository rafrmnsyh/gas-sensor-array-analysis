mod gnuplot;

use eframe::egui::{self, Color32, RichText};
use egui_plot::{Legend, Line, Plot, Points};
use serde::{Deserialize, Deserializer, Serialize};
use std::collections::BTreeMap;
use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::sync::mpsc::{channel, Receiver};

fn nf<'de, D: Deserializer<'de>>(d: D) -> Result<f64, D::Error> {
    Ok(Option::<f64>::deserialize(d)?.unwrap_or(f64::NAN))
}

// ---------- tipe pertukaran dengan engine.py ----------
#[derive(Serialize, Clone, PartialEq)]
pub struct Params {
    cmd: String,
    dataset: String,
    target: String,
    sensors: Vec<String>,
    crop_start: f64,
    crop_end: f64,
    baseline: String,
    baseline_n: usize,
    smooth: String,
    smooth_win: usize,
    smooth_poly: usize,
    log10: bool,
    norm: String,
    features: Vec<String>,
    pca_n: usize,
    model: String,
    hp: f64,
    model_on_pca: bool,
    folds: usize,
    seed: u64,
    group: String,
    sample: usize,
    plot_sensor: usize,
}

#[derive(Deserialize, Clone)]
struct DsMeta {
    key: String,
    title: String,
    description: String,
    sensors: Vec<String>,
    default_target: String,
    shape: Vec<usize>,
    targets: BTreeMap<String, TInfo>,
    groups: BTreeMap<String, usize>,
}
#[derive(Deserialize, Clone)]
struct TInfo {
    #[serde(rename = "type")]
    kind: String,
}

#[derive(Deserialize, Default)]
pub struct Signal {
    pub x: Vec<f64>,
    pub raw_x: Vec<f64>,
    pub raw: Vec<Vec<f64>>,
    pub proc: Vec<Vec<f64>>,
    pub index: usize,
    pub label: String,
}
#[derive(Deserialize, Default)]
pub struct Pca {
    pub scores: Vec<Vec<f64>>,
    pub var: Vec<f64>,
    pub color: Vec<f64>,
}
#[derive(Deserialize, Default)]
pub struct Model {
    #[serde(rename = "type")]
    pub kind: String,
    #[serde(default, deserialize_with = "nf")]
    pub acc: f64,
    #[serde(default, deserialize_with = "nf")]
    pub f1: f64,
    #[serde(default, deserialize_with = "nf")]
    pub chance: f64,
    #[serde(default)]
    pub labels: Vec<String>,
    #[serde(default)]
    pub cm: Vec<Vec<f64>>,
    #[serde(default, deserialize_with = "nf")]
    pub r2: f64,
    #[serde(default, deserialize_with = "nf")]
    pub mae: f64,
    #[serde(default, deserialize_with = "nf")]
    pub rmse: f64,
    #[serde(default, rename = "true")]
    pub truth: Vec<f64>,
    #[serde(default)]
    pub pred: Vec<f64>,
}
#[derive(Deserialize, Default)]
pub struct RunResult {
    #[serde(default)]
    pub warnings: Vec<String>,
    pub dataset: String,
    pub title: String,
    pub xlabel: String,
    pub sensors: Vec<String>,
    pub n_samples: usize,
    pub n_features: usize,
    pub signal: Signal,
    #[serde(default)]
    pub classmeans: BTreeMap<String, Vec<f64>>,
    pub class_sensor: String,
    pub pca: Pca,
    pub model: Model,
    pub folds: usize,
    pub grouped: bool,
}

#[derive(Deserialize, Clone, Default)]
struct BRow {
    dataset: String,
    target: String,
    task: String,
    model: String,
    n: usize,
    #[serde(default, deserialize_with = "nf")]
    acc: f64,
    #[serde(default, deserialize_with = "nf")]
    f1: f64,
    #[serde(default, deserialize_with = "nf")]
    dummy_acc: f64,
    #[serde(default, deserialize_with = "nf")]
    r2: f64,
    #[serde(default, deserialize_with = "nf")]
    rmse: f64,
    #[serde(default, deserialize_with = "nf")]
    dummy_rmse: f64,
}
#[derive(Deserialize, Default)]
struct Bench {
    rows: Vec<BRow>,
}
fn bench_path() -> PathBuf { base_dir().join("results").join("benchmark.json") }
fn load_bench() -> Option<Bench> {
    serde_json::from_str(&std::fs::read_to_string(bench_path()).ok()?).ok()
}

#[derive(Deserialize)]
struct Err_ {
    error: String,
    #[serde(default)]
    trace: String,
}

fn py_path() -> String {
    std::env::var("ENOSE_PY").unwrap_or("C:/Users/MSI-PC/AppData/Local/Programs/Python/Python312/python.exe".into())
}
fn base_dir() -> PathBuf {
    PathBuf::from(std::env::var("ENOSE_DIR").unwrap_or("D:/Semester 5/results/EAS-GAS-SENSOR-ANALYSIS/gas_dashboard".into()))
}
fn call_engine<T: serde::de::DeserializeOwned>(payload: &impl Serialize) -> Result<T, String> {
    let mut ch = Command::new(py_path())
        .arg("engine.py")
        .current_dir(base_dir())
        .env("PYTHONIOENCODING", "utf-8")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("python gagal start: {e}"))?;
    ch.stdin.take().unwrap().write_all(serde_json::to_string(payload).unwrap().as_bytes()).ok();
    let out = ch.wait_with_output().map_err(|e| e.to_string())?;
    let s = String::from_utf8_lossy(&out.stdout).to_string();
    if s.is_empty() {
        return Err(format!("engine tanpa output: {}", String::from_utf8_lossy(&out.stderr)));
    }
    if let Ok(e) = serde_json::from_str::<Err_>(&s) {
        return Err(format!("{}\n{}", e.error, e.trace));
    }
    serde_json::from_str(&s).map_err(|e| format!("JSON salah: {e}"))
}

// ---------- aplikasi ----------
#[derive(PartialEq, Clone, Copy)]
enum Tab { Signal, Pca, Model, Compare, Gnu }

struct App {
    metas: Vec<DsMeta>,
    cur: usize,
    p: Params,
    result: Option<RunResult>,
    used: Option<Params>, // parameter yang menghasilkan `result`
    rx: Option<Receiver<Result<RunResult, String>>>,
    status: String,
    tab: Tab,
    show_raw: bool,
    auto: bool,
    auto_gnu: bool,
    sel: Vec<bool>,
    img: Option<(String, egui::load::Bytes)>,
    img_n: u32,
    gnu_dir: String,
    bench: Option<Bench>,
    brx: Option<Receiver<Result<serde_json::Value, String>>>,
}

fn default_params(m: &DsMeta) -> Params {
    let l = m.shape.get(1).copied().unwrap_or(10);
    Params {
        cmd: "run".into(), dataset: m.key.clone(), target: m.default_target.clone(), sensors: m.sensors.clone(),
        crop_start: 0.0, crop_end: 100.0, baseline: "none".into(), baseline_n: 5.min(l), smooth: "savgol".into(), smooth_win: 11, smooth_poly: 3,
        log10: false, norm: "none".into(), features: ["max", "min", "mean", "std", "slope", "auc", "last"].iter().map(|s| s.to_string()).collect(),
        pca_n: 3, model: "rf".into(), hp: 100.0, model_on_pca: false, folds: 5, seed: 2026, group: m.groups.keys().next().cloned().unwrap_or("none".into()), sample: 0, plot_sensor: 0,
    }
}

impl App {
    fn new(cc: &eframe::CreationContext) -> Self {
        egui_extras::install_image_loaders(&cc.egui_ctx);
        let metas: Vec<DsMeta> = call_engine(&serde_json::json!({"cmd": "meta"})).expect("engine meta gagal (jalankan prepare.py dulu)");
        let p = default_params(&metas[0]);
        let n = metas[0].sensors.len();
        let mut a = App { metas, cur: 0, p, result: None, used: None, rx: None, status: "siap".into(), tab: Tab::Signal, show_raw: false,
            auto: false, auto_gnu: false, sel: vec![true; n], img: None, img_n: 0,
            bench: load_bench(), brx: None, gnu_dir: base_dir().join("gnuplot_out").to_string_lossy().replace('\\', "/") };
        a.run(&cc.egui_ctx);
        a
    }
    fn set_dataset(&mut self, i: usize) {
        self.cur = i;
        self.p = default_params(&self.metas[i]);
        self.sel = vec![true; self.metas[i].sensors.len()];
    }
    fn run(&mut self, ctx: &egui::Context) {
        if self.rx.is_some() { return; }
        let names: Vec<String> = self.metas[self.cur].sensors.iter().zip(&self.sel).filter(|(_, s)| **s).map(|(n, _)| n.clone()).collect();
        if names.is_empty() { self.status = "pilih minimal 1 sensor".into(); return; }
        self.p.sensors = names;
        self.p.plot_sensor = self.p.plot_sensor.min(self.p.sensors.len() - 1);
        let p = self.p.clone();
        let (tx, rx) = channel();
        let c = ctx.clone();
        std::thread::spawn(move || { let _ = tx.send(call_engine::<RunResult>(&p)); c.request_repaint(); });
        self.rx = Some(rx);
        self.used = Some(self.p.clone());
        self.status = "menghitung...".into();
    }
    fn plot_gnu(&mut self, ctx: &egui::Context) {
        let (Some(r), Some(u)) = (&self.result, &self.used) else { return };
        match gnuplot::render(std::path::Path::new(&self.gnu_dir), u, r) {
            Ok(png) => match std::fs::read(&png) {
                Ok(b) => {
                    ctx.forget_all_images();
                    self.img_n += 1;
                    self.img = Some((format!("bytes://plot{}.png", self.img_n), egui::load::Bytes::Shared(b.into())));
                    self.status = format!("GNUplot OK -> {}", png.display());
                }
                Err(e) => self.status = format!("png tak terbaca: {e}"),
            },
            Err(e) => self.status = e,
        }
    }
}

fn cls_color(i: usize, n: usize) -> Color32 {
    egui::ecolor::Hsva::new(i as f32 / n.max(1) as f32 * 0.85, 0.75, 0.95, 1.0).into()
}
fn grad(t: f32) -> Color32 { Color32::from_rgb((255.0 * t) as u8, 90, (255.0 * (1.0 - t)) as u8) }

impl eframe::App for App {
    fn update(&mut self, ctx: &egui::Context, _: &mut eframe::Frame) {
        if let Some(rx) = &self.brx {
            if let Ok(res) = rx.try_recv() {
                self.brx = None;
                match res { Ok(_) => { self.bench = load_bench(); self.status = "benchmark selesai".into(); } Err(e) => self.status = format!("ERROR bench: {e}") }
            }
        }
        if let Some(rx) = &self.rx {
            if let Ok(res) = rx.try_recv() {
                self.rx = None;
                match res {
                    Ok(r) => { self.status = format!("selesai: {} sampel, {} fitur", r.n_samples, r.n_features); self.result = Some(r); if self.auto_gnu { self.plot_gnu(ctx); } }
                    Err(e) => self.status = format!("ERROR: {e}"),
                }
            }
        }
        let before = self.p.clone();
        let before_sel = self.sel.clone();
        let meta = self.metas[self.cur].clone();
        let mut run_clicked = false;
        let mut gnu_clicked = false;
        let mut new_ds: Option<usize> = None;

        egui::SidePanel::left("params").default_width(330.0).show(ctx, |ui| {
            egui::ScrollArea::vertical().show(ui, |ui| {
                ui.heading("Parameter");
                egui::ComboBox::from_label("dataset").selected_text(&meta.title).show_ui(ui, |ui| {
                    for (i, m) in self.metas.iter().enumerate() {
                        if ui.selectable_label(i == self.cur, &m.title).clicked() { new_ds = Some(i); }
                    }
                });
                ui.label(RichText::new(&meta.description).small());
                ui.separator();
                egui::ComboBox::from_label("target").selected_text(&self.p.target).show_ui(ui, |ui| {
                    for (k, t) in &meta.targets { ui.selectable_value(&mut self.p.target, k.clone(), format!("{k} [{}]", t.kind)); }
                });
                ui.collapsing("Sensor", |ui| {
                    ui.horizontal(|ui| {
                        if ui.small_button("semua").clicked() { self.sel.iter_mut().for_each(|s| *s = true); }
                        if ui.small_button("tidak ada").clicked() { self.sel.iter_mut().for_each(|s| *s = false); }
                    });
                    ui.horizontal_wrapped(|ui| {
                        for (i, n) in meta.sensors.iter().enumerate() { ui.checkbox(&mut self.sel[i], n); }
                    });
                });
                ui.collapsing("Preprocessing", |ui| {
                    ui.add(egui::Slider::new(&mut self.p.crop_start, 0.0..=90.0).text("crop awal %"));
                    ui.add(egui::Slider::new(&mut self.p.crop_end, 10.0..=100.0).text("crop akhir %"));
                    egui::ComboBox::from_label("baseline").selected_text(&self.p.baseline).show_ui(ui, |ui| {
                        for v in ["none", "subtract", "ratio"] { ui.selectable_value(&mut self.p.baseline, v.to_string(), v); }
                    });
                    ui.add(egui::Slider::new(&mut self.p.baseline_n, 1..=50).text("titik baseline"));
                    egui::ComboBox::from_label("smoothing").selected_text(&self.p.smooth).show_ui(ui, |ui| {
                        for v in ["none", "moving_average", "savgol"] { ui.selectable_value(&mut self.p.smooth, v.to_string(), v); }
                    });
                    ui.add(egui::Slider::new(&mut self.p.smooth_win, 3..=51).text("jendela"));
                    ui.add(egui::Slider::new(&mut self.p.smooth_poly, 1..=5).text("orde savgol"));
                    ui.checkbox(&mut self.p.log10, "log10");
                    egui::ComboBox::from_label("normalisasi").selected_text(&self.p.norm).show_ui(ui, |ui| {
                        for v in ["none", "zscore", "minmax"] { ui.selectable_value(&mut self.p.norm, v.to_string(), v); }
                    });
                });
                ui.collapsing("Fitur & PCA", |ui| {
                    for f in ["max", "min", "mean", "std", "slope", "auc", "last"] {
                        let mut on = self.p.features.iter().any(|x| x == f);
                        if ui.checkbox(&mut on, f).changed() {
                            if on { self.p.features.push(f.into()); } else { self.p.features.retain(|x| x != f); }
                        }
                    }
                    ui.add(egui::Slider::new(&mut self.p.pca_n, 2..=10).text("komponen PCA"));
                });
                ui.collapsing("Model", |ui| {
                    egui::ComboBox::from_label("model").selected_text(&self.p.model).show_ui(ui, |ui| {
                        for v in ["rf", "knn", "svm", "linear"] { ui.selectable_value(&mut self.p.model, v.to_string(), v); }
                    });
                    ui.add(egui::DragValue::new(&mut self.p.hp).speed(0.5).range(0.01..=1000.0).prefix("hyperparam: "));
                    ui.label(RichText::new("rf: n_trees | knn: k | svm: C | linear: C (cls) / alpha (reg)").small());
                    ui.checkbox(&mut self.p.model_on_pca, "latih model pada skor PCA");
                    ui.add(egui::Slider::new(&mut self.p.folds, 2..=10).text("folds CV"));
                    ui.add(egui::DragValue::new(&mut self.p.seed).prefix("seed: "));
                    egui::ComboBox::from_label("group CV").selected_text(&self.p.group).show_ui(ui, |ui| {
                        ui.selectable_value(&mut self.p.group, "none".to_string(), "none");
                        for k in meta.groups.keys() { ui.selectable_value(&mut self.p.group, k.clone(), k); }
                    });
                });
                ui.collapsing("Tampilan", |ui| {
                    ui.add(egui::Slider::new(&mut self.p.sample, 0..=meta.shape[0].saturating_sub(1)).text("sampel #"));
                    ui.add(egui::Slider::new(&mut self.p.plot_sensor, 0..=self.sel.iter().filter(|s| **s).count().saturating_sub(1)).text("sensor rata-rata kelas"));
                });
                ui.separator();
                ui.checkbox(&mut self.auto, "auto-hitung saat parameter berubah");
                ui.checkbox(&mut self.auto_gnu, "auto GNUplot setelah hitung");
                ui.horizontal(|ui| {
                    if ui.add_enabled(self.rx.is_none(), egui::Button::new("Hitung")).clicked() { run_clicked = true; }
                    if ui.add_enabled(self.result.is_some(), egui::Button::new("Plot GNUplot")).clicked() { gnu_clicked = true; }
                });
                if ui.add_enabled(self.brx.is_none(), egui::Button::new("Jalankan benchmark seragam (3 dataset)")).clicked() {
                    let (tx, rx) = channel(); let c = ctx.clone();
                    std::thread::spawn(move || { let _ = tx.send(call_engine::<serde_json::Value>(&serde_json::json!({"cmd": "bench"}))); c.request_repaint(); });
                    self.brx = Some(rx); self.status = "benchmark berjalan (beberapa menit)...".into();
                }
                ui.horizontal(|ui| { ui.label("folder:"); ui.text_edit_singleline(&mut self.gnu_dir); });
            });
        });

        if let Some(i) = new_ds { self.set_dataset(i); run_clicked = true; }
        else if self.auto && (before != self.p || before_sel != self.sel) { run_clicked = true; }
        if run_clicked { self.run(ctx); }
        if gnu_clicked { self.plot_gnu(ctx); }

        egui::TopBottomPanel::bottom("st").show(ctx, |ui| {
            ui.horizontal(|ui| {
                if self.rx.is_some() { ui.spinner(); }
                ui.label(&self.status);
            });
            if let Some(r) = &self.result { for w in &r.warnings { ui.colored_label(Color32::YELLOW, w); } }
        });
        egui::TopBottomPanel::top("tabs").show(ctx, |ui| {
            ui.horizontal(|ui| {
                for (t, n) in [(Tab::Signal, "Sinyal"), (Tab::Pca, "PCA"), (Tab::Model, "Model"), (Tab::Compare, "Perbandingan"), (Tab::Gnu, "GNUplot")] { ui.selectable_value(&mut self.tab, t, n); }
                if let Some(r) = &self.result { ui.separator(); ui.label(format!("{} | {}", r.title, if r.model.kind == "cls" { format!("acc {:.3}  F1 {:.3}", r.model.acc, r.model.f1) } else { format!("R2 {:.3}  MAE {:.3}", r.model.r2, r.model.mae) })); }
            });
        });

        egui::CentralPanel::default().show(ctx, |ui| {
            if self.tab == Tab::Compare {
                match &self.bench {
                    None => { ui.label("results/benchmark.json belum ada: klik 'Jalankan benchmark seragam'."); }
                    Some(b) => { egui::ScrollArea::both().show(ui, |ui| {
                        ui.label("Pipeline & parameter identik untuk semua dataset; CV grup (5 fold). Regresi: RMSE (baseline = rata-rata latih). Kelas: akurasi (baseline = kelas mayoritas latih).");
                        egui::Grid::new("cmp").striped(true).show(ui, |ui| {
                            for h in ["dataset", "target", "N", "model", "metrik utama", "baseline", "R2 / F1"] { ui.strong(h); }
                            ui.end_row();
                            for r in &b.rows {
                                ui.label(&r.dataset); ui.label(&r.target); ui.label(r.n.to_string()); ui.label(&r.model);
                                if r.task == "reg" {
                                    ui.label(format!("RMSE {:.3}", r.rmse)); ui.label(format!("{:.3}", r.dummy_rmse)); ui.label(format!("R2 {:.3}", r.r2));
                                } else {
                                    ui.label(format!("acc {:.3}", r.acc)); ui.label(format!("{:.3}", r.dummy_acc)); ui.label(format!("F1 {:.3}", r.f1));
                                }
                                ui.end_row();
                            }
                        });
                    }); }
                };
                return;
            }
            let Some(r) = &self.result else { ui.label("belum ada hasil"); return; };
            match self.tab {
                Tab::Signal => {
                    ui.horizontal(|ui| {
                        ui.checkbox(&mut self.show_raw, "tampilkan mentah");
                        ui.label(format!("sampel #{} label={}", r.signal.index, r.signal.label));
                    });
                    let (xs, ys) = if self.show_raw { (&r.signal.raw_x, &r.signal.raw) } else { (&r.signal.x, &r.signal.proc) };
                    let h = ui.available_height() * if r.classmeans.is_empty() { 1.0 } else { 0.55 };
                    Plot::new("sig").height(h).legend(Legend::default()).x_axis_label(r.xlabel.clone()).show(ui, |pl| {
                        for (i, ch) in ys.iter().enumerate() {
                            let pts: Vec<[f64; 2]> = xs.iter().zip(ch).map(|(a, b)| [*a, *b]).collect();
                            pl.line(Line::new(pts).name(&r.sensors[i]).color(cls_color(i, ys.len())));
                        }
                    });
                    if !r.classmeans.is_empty() {
                        ui.label(format!("rata-rata terproses per kelas, sensor {}", r.class_sensor));
                        Plot::new("cm").legend(Legend::default()).show(ui, |pl| {
                            let n = r.classmeans.len();
                            for (i, (k, v)) in r.classmeans.iter().enumerate() {
                                let pts: Vec<[f64; 2]> = r.signal.x.iter().zip(v).map(|(a, b)| [*a, *b]).collect();
                                pl.line(Line::new(pts).name(k).color(cls_color(i, n)));
                            }
                        });
                    }
                }
                Tab::Pca => {
                    ui.label(format!("PC1 {:.1}%  PC2 {:.1}%  (fitur: {})", r.pca.var[0] * 100.0, r.pca.var.get(1).copied().unwrap_or(0.0) * 100.0, r.n_features));
                    let (lo, hi) = r.pca.color.iter().fold((f64::MAX, f64::MIN), |(a, b), v| (a.min(*v), b.max(*v)));
                    let ncls = if r.model.kind == "cls" { r.model.labels.len() } else { 0 };
                    Plot::new("pca").legend(Legend::default()).x_axis_label("PC1").y_axis_label("PC2").show(ui, |pl| {
                        if ncls > 0 {
                            for c in 0..ncls {
                                let pts: Vec<[f64; 2]> = r.pca.scores.iter().zip(&r.pca.color).filter(|(_, k)| **k as usize == c).map(|(s, _)| [s[0], s[1]]).collect();
                                pl.points(Points::new(pts).radius(3.5).color(cls_color(c, ncls)).name(&r.model.labels[c]));
                            }
                        } else {
                            for (s, v) in r.pca.scores.iter().zip(&r.pca.color) {
                                pl.points(Points::new(vec![[s[0], s[1]]]).radius(3.5).color(grad(((*v - lo) / (hi - lo + 1e-12)) as f32)));
                            }
                        }
                    });
                }
                Tab::Model => {
                    let m = &r.model;
                    if m.kind == "reg" {
                        ui.label(format!("R2={:.3}  MAE={:.3}  RMSE={:.3}  ({}-fold CV{})", m.r2, m.mae, m.rmse, r.folds, if r.grouped { ", group" } else { "" }));
                        let hi = m.truth.iter().cloned().fold(f64::MIN, f64::max);
                        let lo = m.truth.iter().cloned().fold(f64::MAX, f64::min);
                        Plot::new("reg").data_aspect(1.0).x_axis_label("aktual").y_axis_label("prediksi").show(ui, |pl| {
                            pl.line(Line::new(vec![[lo, lo], [hi, hi]]).color(Color32::GRAY).name("ideal"));
                            pl.points(Points::new(m.truth.iter().zip(&m.pred).map(|(a, b)| [*a, *b]).collect::<Vec<_>>()).radius(3.0).color(Color32::LIGHT_GREEN));
                        });
                    } else {
                        ui.label(format!("acc={:.3} F1(macro)={:.3} baseline-kelas-mayoritas={:.3} ({}-fold CV{})", m.acc, m.f1, m.chance, r.folds, if r.grouped { ", group" } else { "" }));
                        let n = m.cm.len();
                        let side = ui.available_width().min(ui.available_height() - 20.0);
                        let (rect, _) = ui.allocate_exact_size(egui::vec2(side, side), egui::Sense::hover());
                        let s = side / n.max(1) as f32;
                        for i in 0..n {
                            let tot: f64 = m.cm[i].iter().sum::<f64>().max(1.0);
                            for j in 0..n {
                                let v = (m.cm[i][j] / tot) as f32;
                                let rc = egui::Rect::from_min_size(rect.min + egui::vec2(j as f32 * s, i as f32 * s), egui::vec2(s, s));
                                ui.painter().rect_filled(rc, 0.0, Color32::from_rgb(255, (255.0 * (1.0 - v)) as u8, (255.0 * (1.0 - v)) as u8));
                                if n <= 12 { ui.painter().text(rc.center(), egui::Align2::CENTER_CENTER, format!("{}", m.cm[i][j]), egui::FontId::proportional(11.0), Color32::BLACK); }
                            }
                        }
                        ui.label(format!("baris=aktual kolom=prediksi | kelas: {}", m.labels.join(", ")));
                    }
                }
                Tab::Compare => {}
                Tab::Gnu => {
                    if let Some(u) = &self.used { ui.label(RichText::new(format!("Parameter: target={} model={} smooth={} baseline={} norm={} log10={} fitur={}", u.target, u.model, u.smooth, u.baseline, u.norm, u.log10, u.features.join(","))).small()); }
                    match &self.img {
                        Some((uri, b)) => { egui::ScrollArea::both().show(ui, |ui| { ui.add(egui::Image::from_bytes(uri.clone(), b.clone()).shrink_to_fit()); }); }
                        None => { ui.label("Klik 'Plot GNUplot' di panel kiri."); }
                    }
                }
            }
        });
    }
}

fn selftest() {
    // gas_dashboard.exe --selftest : tiap dataset -> engine -> gnuplot, tanpa GUI
    let metas: Vec<DsMeta> = call_engine(&serde_json::json!({"cmd": "meta"})).unwrap();
    for m in &metas {
        let p = default_params(m);
        
        let r: RunResult = match call_engine(&p) { Ok(r) => r, Err(e) => { println!("{}: ENGINE FAIL {e}", m.key); continue; } };
        let dir = base_dir().join("gnuplot_out").join(&m.key);
        match gnuplot::render(&dir, &p, &r) {
            Ok(png) => println!("{}: OK {} ({} bytes) model={}", m.key, png.display(), std::fs::metadata(&png).map(|x| x.len()).unwrap_or(0), r.model.kind),
            Err(e) => println!("{}: GNUPLOT FAIL {e}", m.key),
        }
    }
}

fn main() -> eframe::Result {
    if std::env::args().any(|a| a == "--selftest") { selftest(); return Ok(()); }
    let opts = eframe::NativeOptions { viewport: egui::ViewportBuilder::default().with_inner_size([1400.0, 850.0]), ..Default::default() };
    eframe::run_native("Gas Sensor Dashboard - UCI 322/308/270", opts, Box::new(|cc| Ok(Box::new(App::new(cc)))))
}
