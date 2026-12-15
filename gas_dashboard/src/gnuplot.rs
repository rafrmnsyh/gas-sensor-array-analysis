// gnuplot.rs: tulis data + script GNUplot dari hasil engine & parameter yang SAMA dengan yang dipakai dashboard.
use crate::{Params, RunResult};
use std::fmt::Write as _;
use std::path::{Path, PathBuf};
use std::process::Command;

fn q(s: &str) -> String {
    s.replace('"', "'").replace('\\', "/")
}

pub fn render(dir: &Path, p: &Params, r: &RunResult) -> Result<PathBuf, String> {
    std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    let w = |name: &str, s: String| std::fs::write(dir.join(name), s).map_err(|e| e.to_string());
    let ns = r.sensors.len();
    // --- data sinyal (mentah & hasil preprocessing, satu kolom per sensor)
    let dump = |x: &Vec<f64>, ch: &Vec<Vec<f64>>| {
        let mut s = String::new();
        for (i, xv) in x.iter().enumerate() {
            let _ = write!(s, "{xv}");
            for c in ch { let _ = write!(s, " {}", c.get(i).copied().unwrap_or(0.0)); }
            s.push('\n');
        }
        s
    };
    w("raw.dat", dump(&r.signal.raw_x, &r.signal.raw))?;
    w("proc.dat", dump(&r.signal.x, &r.signal.proc))?;
    // --- PCA
    let mut s = String::new();
    for (i, sc) in r.pca.scores.iter().enumerate() {
        let _ = writeln!(s, "{} {} {}", sc[0], sc.get(1).copied().unwrap_or(0.0), r.pca.color.get(i).copied().unwrap_or(0.0));
    }
    w("pca.dat", s)?;
    // --- model
    let m = &r.model;
    let model_plot;
    let model_title;
    if m.kind == "reg" {
        let mut s = String::new();
        for (a, b) in m.truth.iter().zip(&m.pred) { let _ = writeln!(s, "{a} {b}"); }
        w("model.dat", s)?;
        let hi = m.truth.iter().cloned().fold(f64::MIN, f64::max);
        let lo = m.truth.iter().cloned().fold(f64::MAX, f64::min);
        model_title = format!("Regresi {} ({}-fold CV): R2={:.3} MAE={:.3} RMSE={:.3}", q(&p.target), r.folds, m.r2, m.mae, m.rmse);
        model_plot = format!(
            "set xlabel 'aktual'; set ylabel 'prediksi'\nset size square\nplot 'model.dat' u 1:2 w p pt 7 ps 0.6 lc rgb '#2a9d8f' t 'sampel', x w l lw 2 lc rgb 'gray' t 'ideal'\nset size nosquare\n# range {lo}..{hi}\n");
    } else {
        let mut s = String::new();
        for row in &m.cm {
            let tot: f64 = row.iter().sum::<f64>().max(1.0);
            let line: Vec<String> = row.iter().map(|v| format!("{}", *v / tot)).collect();
            s.push_str(&line.join(" ")); s.push('\n');
        }
        w("cm.dat", s)?;
        model_title = format!("Confusion matrix {} ({}-fold CV{}): acc={:.3} F1={:.3}", q(&p.target), r.folds, if r.grouped { ", group" } else { "" }, m.acc, m.f1);
        let n = m.labels.len();
        let tk: Vec<String> = m.labels.iter().enumerate().map(|(i, l)| format!("\"{}\" {}", q(l), i)).collect();
        let tk = tk.join(", ");
        let lbl = if n <= 12 { "replot 'cm.dat' matrix using 1:2:(sprintf('%.2f',$3)) w labels notitle font ',9' tc rgb 'black'\n" } else { "" };
        model_plot = format!("set xlabel 'prediksi'; set ylabel 'aktual'\nset xrange [-0.5:{h}]\nset yrange [{h}:-0.5]\nset cbrange [0:1]\nset palette defined (0 'white', 1 'dark-red')\nset xtics ({tk}) rotate by -45\nset ytics ({tk})\nunset grid\nplot 'cm.dat' matrix w image notitle\n{lbl}set xtics auto rotate by 0\nset ytics auto\nset grid\nset yrange [*:*]\nset xrange [*:*]\nunset cbrange\n", h = n as f64 - 0.5);
    }
    // --- rata-rata per kelas (kalau ada)
    let mut keys: Vec<&String> = r.classmeans.keys().collect();
    keys.sort();
    if !keys.is_empty() {
        let mut s = String::new();
        for i in 0..r.signal.x.len() {
            let _ = write!(s, "{}", r.signal.x[i]);
            for k in &keys { let _ = write!(s, " {}", r.classmeans[*k].get(i).copied().unwrap_or(0.0)); }
            s.push('\n');
        }
        w("classmeans.dat", s)?;
    }
    // --- script
    let var = |i: usize| r.pca.var.get(i).copied().unwrap_or(0.0) * 100.0;
    let mut g = String::new();
    let param_line = format!(
        "dataset={} | target={} | crop {}-{}% | baseline={}({}) | smooth={}(w={},p={}) | log10={} | norm={}\\nfitur={} | PCA n={} | model={} hp={} on_pca={} | folds={} seed={} group={} | sensor={}",
        r.dataset, q(&p.target), p.crop_start, p.crop_end, p.baseline, p.baseline_n, p.smooth, p.smooth_win, p.smooth_poly, p.log10, p.norm,
        p.features.join(","), p.pca_n, p.model, p.hp, p.model_on_pca, p.folds, p.seed, p.group, r.sensors.len());
    let _ = writeln!(g, "set terminal pngcairo size 1500,1050 font 'Arial,11'\nset output 'plot.png'\nset termoption noenhanced\nset grid\nset tmargin 3\nset lmargin 9\nset rmargin 12");
    let cols = ["#1f77b4","#ff7f0e","#2ca02c","#d62728","#9467bd","#8c564b","#e377c2","#7f7f7f","#bcbd22","#17becf","#000000","#a6761d"];
    for (i, c) in cols.iter().enumerate() { let _ = writeln!(g, "set linetype {} lc rgb '{}' lw 1.5", i + 1, c); }
    let _ = writeln!(g, "set linetype cycle 12");
    let _ = writeln!(g, "set multiplot title \"{}\\n{}\" font ',11'", q(&r.title), param_line.replace('"', "'"));
    let _ = writeln!(g, "set origin 0.0,0.5; set size 0.5,0.45");
    // 1: sinyal hasil preprocessing
    let key = if ns > 12 { "unset key" } else { "set key outside right top" };
    let _ = writeln!(g, "{key}\nset title 'Sinyal terproses, sampel #{} (label {})'\nset xlabel '{}'; set ylabel 'respons'", r.signal.index, q(&r.signal.label), q(&r.xlabel));
    let _ = writeln!(g, "plot for [i=2:{}] 'proc.dat' u 1:i w l lw 1.5 t word('{}', i-1)", ns + 1, r.sensors.iter().map(|s| s.replace(' ', "_")).collect::<Vec<_>>().join(" "));
    // 2: mentah
    let _ = writeln!(g, "set origin 0.5,0.5; set size 0.5,0.45\nset title 'Sinyal mentah (sebelum preprocessing)'");
    let _ = writeln!(g, "plot for [i=2:{}] 'raw.dat' u 1:i w l lw 1.5 t word('{}', i-1)", ns + 1, r.sensors.iter().map(|s| s.replace(' ', "_")).collect::<Vec<_>>().join(" "));
    // 3: PCA
    let _ = writeln!(g, "unset key\nset origin 0.0,0.0; set size 0.5,0.47\nset title 'PCA (PC1 {:.1}%, PC2 {:.1}%) warna = {}'\nset xlabel 'PC1'; set ylabel 'PC2'", var(0), var(1), q(&p.target));
    let _ = writeln!(g, "set palette rgbformulae 33,13,10\nplot 'pca.dat' u 1:2:3 w p pt 7 ps 0.8 lc palette notitle");
    // 4: model
    let _ = writeln!(g, "set origin 0.5,0.0; set size 0.5,0.47\nset title \"{}\"\n{}", model_title, model_plot);
    let _ = writeln!(g, "unset multiplot");
    w("plot.gp", g)?;
    let exe = ["C:/Program Files/gnuplot/bin/gnuplot.exe"].iter().find(|p| Path::new(p).exists()).map(|s| s.to_string()).unwrap_or("gnuplot".into());
    let out = Command::new(exe).arg("plot.gp").current_dir(dir).output().map_err(|e| format!("gnuplot tidak bisa dijalankan: {e}"))?;
    let err = String::from_utf8_lossy(&out.stderr).replace('\0', "");
    if !out.status.success() || err.contains("line ") && err.to_lowercase().contains("error") {
        return Err(format!("gnuplot error:\n{err}"));
    }
    Ok(dir.join("plot.png"))
}
