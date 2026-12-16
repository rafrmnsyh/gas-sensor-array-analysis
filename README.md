# Gas Sensor Array Analysis — UCI 322 (Gas Sensor Array under Dynamic Gas Mixtures)

Proyek EAS Sistem Pengolahan Sinyal (Ganjil 2026/2027, dosen Ahmad Radhy). Repositori **kelompok**; bagian yang sudah dikerjakan di sini = **UCI 322 etilena–CO** (Bagian 1.1–1.5, 2, 3 dokumen tugas). UCI 308 (Bagian 1.6, 4) dan UCI 270 (bonus) adalah tanggung jawab anggota lain — hanya template di `integration/`.

> **Dua bagian:** (1) UCI 322 individual (PINN, laporan `report/individual`) — folder-folder di bawah; (2) **analisis seragam UCI 322 + 308 + 270 + dasbor Rust + laporan + PPT** — lihat [`gas_dashboard/`](gas_dashboard/README.md).

## Tujuan dan dataset
Menaksir dinamika sensor MOX dan konsentrasi gas dari larik 16 sensor (100 Hz, ±12 jam) memakai algoritma pengolahan sinyal buatan sendiri dan model berpandu fisika (PyTorch). Dataset: UCI 322, DOI 10.24432/C5WP4C ([halaman](https://archive.ics.uci.edu/dataset/322/gas)). Penggunaan: riset non-komersial (teks halaman UCI; field lisensi API kosong).

## Metode (ringkas)
Grid seragam 100 Hz → PSD Welch → FIR Kaiser + desimasi 100→10→1 Hz → turunan Savitzky–Golay → fit respons tangga (orde-1 + tunda) → P1 (multiple shooting, Euler terdiferensiasi) → P2 (MLP + residual ODE, grid fraksi label × λ × 3 seed). Detail dan angka: `report/individual/main.pdf`.

## Instalasi (Windows, Python 3.12)
```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```
Alat lain: GNUPlot ≥ 6, MiKTeX (pdflatex, bibtex, IEEEtran), Git.

## Data mentah (tidak di Git)
Unduh https://archive.ics.uci.edu/static/public/322/gas+sensor+array+under+dynamic+gas+mixtures.zip dan ekstrak ke
`data/raw/uci322/gas+sensor+array+under+dynamic+gas+mixtures/` (berisi `ethylene_CO.txt`, `ethylene_methane.txt`). Verifikasi SHA-256 di `data/raw/uci322/SHA256SUMS.txt` (disalin ke `docs/DATASET_DOCUMENTATION_UCI322.md`). Server UCI tidak mendukung *resume*; unduh ulang bila terputus.

## Menjalankan (dari root repositori)
| Perintah | Hasil | Waktu ≈ |
|---|---|---|
| `.venv\Scripts\python src\main.py validate` | `results/analysis/validation_uci322.json` | 0.5 menit |
| `.venv\Scripts\python src\main.py part1` | `part1_metrics.json`, data `.dat` GNUPlot, cache 1 Hz (`data/processed/`) | 1 menit |
| `.venv\Scripts\python src\main.py eda` | tabel fitur, korelasi, plateau | 1 menit |
| `.venv\Scripts\python src\main.py part2` | `part2_metrics.json`, `p1_sim.dat` | 2.5 menit |
| `.venv\Scripts\python src\main.py part3` | `part3_results.json` (+ `part3_meta.json`) | 8 menit |
| `.venv\Scripts\python src\main.py export` | tabel `.tex`, `numbers.tex`, **semua figur GNUPlot** | 1 menit |
| `.venv\Scripts\python src\main.py all` | semuanya berurutan | ±15 menit |
| `.venv\Scripts\python -m pytest tests -q` | 17 tes | 6 detik |

Seed global 2026; dua kali eksekusi `part3` menghasilkan angka identik pada mesin pengembang (CPU).

## Figur GNUPlot
`gnuplot\fig_*.gp` (11 skrip) → `results\figures\fig_*.pdf`. Jalankan satu: `gnuplot gnuplot\fig_psd.gp` (dari root). Data sumber: `results/analysis/gp/*.dat`. Tidak ada grafik final dari Matplotlib.

## Laporan LaTeX
```powershell
cd report\individual
pdflatex main; bibtex main; pdflatex main; pdflatex main
```
Output `report/individual/main.pdf` (IEEEtran, 9 halaman). Template laporan kelompok: `report/group/` (placeholder, tidak berisi hasil fiktif).

## Struktur
```
src/            config, data_loader, data_validation, preprocessing, signal_processing,
                feature_extraction, analysis (Bagian 1), physics, pinn (Bagian 2-3), export_results, main, qa_checks
gnuplot/        style.gp + fig_*.gp          tests/   17 tes pytest
data/           raw/ (di-ignore) processed/ (cache 1 Hz)  intermediate/ (di-ignore)
results/        analysis/ (JSON + gp/*.dat)  figures/  tables/
report/         individual/ (IEEEtran)  group/ (template)
integration/    panduan + template UCI 308/270 + perbandingan
docs/           ENVIRONMENT_AUDIT, EAS_REQUIREMENT_MATRIX, DATASET_DOCUMENTATION_UCI322,
                V4_TO_V5_MIGRATION_AUDIT, FINAL_QA_REPORT
```

## Anggota kelompok
| Nama | NRP | Dataset |
|---|---|---|
| Tera Athena Kirana Mecca (Kirana) | 2042251102 | UCI 270 |
| Irsyad Wiratama | 2042241094 | UCI 308 |
| Mochamad Rafly Firmansyah | 2042241130 | UCI 322 |

**Kontribusi:** tiap anggota mengolah dataset bagiannya masing-masing (UCI 322, 308, 270). Mochamad Rafly Firmansyah mengolah dataset bagiannya (UCI 322: PINN, `report/individual`), menggabungkan hasil olahan ketiga dataset, dan membuat dasbor Rust.

## Keterbatasan penting
- Kit starter dosen (`eas_data.py`, `eas_physics.py`, `eas_pinn.py`) tidak tersedia saat pengerjaan; nama fungsi mengikuti uraian dokumen tetapi tanda tangannya tidak dijamin identik.
- PDF referensi [2] (Karniadakis) dan [7] (Savitzky–Golay) tidak dibuka; dikutip dari daftar dosen.
- PDF referensi berlisensi di `docs/refs_pdf/` **tidak** ikut Git.
