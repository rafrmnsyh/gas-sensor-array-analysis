# Analisis seragam UCI 322 / 308 / 270 + dasbor Rust

Satu pipeline, satu protokol evaluasi, keluaran berformat sama untuk tiga dataset larik sensor gas UCI:
[322](https://archive.ics.uci.edu/dataset/322/gas) (etilena–CO dinamis), [308](https://archive.ics.uci.edu/dataset/308) (modulasi aliran), [270](https://archive.ics.uci.edu/dataset/270) (drift 10 batch).
Dataset **tidak** disertakan (lisensi/ukuran): unduh ke `../data/raw/uci322|uci308|uci270` (lihat README induk).

## Pipeline (sama untuk semua)
`X(N,L,C)` → Savitzky–Golay (w=11, orde 3) → 7 fitur/sensor → PCA → RF · kNN · SVM · linear (hiperparameter tetap) → CV **berkelompok** 5-lipatan (blok waktu untuk 322, batch untuk 308/270), seed 2026, dengan baseline (rerata latih / kelas mayoritas).
Satu pengecualian: UCI 270 berisi 8 deskriptor ringkasan, bukan sinyal waktu → baseline & SG dilewati otomatis.

## Cara jalan (Windows)
```
python prepare.py            # data mentah -> cache/*.npz + *.json   (butuh numpy, pandas)
echo {"cmd":"bench"} | python engine.py   # -> results/benchmark.json (±6 menit; butuh scikit-learn, scipy)
python make_assets.py        # figur GNUplot, tabel & makro LaTeX (butuh gnuplot, pdftoppm)
cd report && pdflatex main && bibtex main && pdflatex main && pdflatex main
cargo build --release        # dasbor; lalu run.bat  (python di ENOSE_PY, folder di ENOSE_DIR bila bukan default)
python ppt/build_ppt.py      # butuh ppt/template.pptx (tidak di repo) + python-pptx
```
Jalur default di `src/main.rs` (`D:/Semester 5/...`) dan interpreter Python (`ENOSE_PY`) perlu disesuaikan di mesin lain.

## Isi
| Berkas | Fungsi |
|---|---|
| `prepare.py` | memuat 3 dataset ke skema seragam |
| `engine.py` | pipeline + `bench`; dipanggil dasbor lewat JSON stdin/stdout |
| `src/` | dasbor Rust (egui): tab Sinyal, PCA, Model, Perbandingan, GNUplot |
| `results/benchmark.json` | 32 hasil (3 dataset × target × 4 model) |
| `report/main.tex`, `main.pdf` | laporan IEEEtran gabungan (4 hal) |
| `ppt/build_ppt.py` | membuat PPT dari template + angka JSON (PPT & template tidak di repo: aset berlisensi) |

## Tampilan dasbor
Tangkapan layar jendela dasbor (tab Sinyal, PCA, Model, GNUplot per dataset, dan Perbandingan) ada di [`screenshots/`](screenshots/).

| UCI 322 | UCI 308 | UCI 270 |
|---|---|---|
| ![322](screenshots/Dashboard_UCI_322_4_GNUplot.png) | ![308](screenshots/Dashboard_UCI_308_4_GNUplot.png) | ![270](screenshots/Dashboard_UCI_270_4_GNUplot.png) |

![Perbandingan](screenshots/Dashboard_Perbandingan_3_dataset.png)

## Keterbatasan (jujur)
- UCI 308 hanya 58 sampel, satu seed; hasil antar model fluktuatif.
- Label kelas UCI 322 diturunkan dari set point (ambang 0,5 ppm), bukan label asli.
- Model linear lebih buruk dari baseline pada UCI 270 (konsentrasi); hiperparameter tidak dituning.
- Hasil PINN UCI 322 di laporan berasal dari protokol lain (split waktu) dan tidak sebanding langsung.
- `--selftest` dasbor lolos; tampilan GUI tidak diperiksa secara otomatis.
- Penggunaan data UCI 322: halaman UCI membatasi pada riset non-komersial.
