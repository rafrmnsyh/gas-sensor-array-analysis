# Panduan Integrasi Kelompok — EAS SPS (Gas Sensor Array)

Pembagian (master prompt V5): Anggota 1 → UCI 322, Anggota 2 → UCI 308, Anggota 3 → UCI 270. Nama anggota **belum diisi** (tidak diketahui sistem; isi di `README.md` bagian Kontribusi).

**Prinsip:** yang diseragamkan adalah dokumentasi, kualitas, dan keterlacakan — **bukan** metode prapemrosesan (tiap dataset berbeda: 322 = deret waktu 100 Hz, 308 = 58 deret 25 Hz berflow-modulasi, 270 = fitur ringkasan 128-dimensi, bukan sinyal mentah).

## 1. Paket yang wajib diserahkan tiap anggota
| # | Item | Lokasi |
|---|---|---|
| 1 | Dokumentasi dataset (sumber, DOI, lisensi, struktur, hash SHA-256, temuan kualitas) | `docs/DATASET_DOCUMENTATION_UCI<ID>.md` |
| 2 | Kode Python | `src/uci<ID>/` (modul, tidak menimpa `src/` milik orang lain) atau berkas dengan awalan `uci<ID>_` |
| 3 | Metodologi dan parameter (semua dengan alasan/sumber) | `src/uci<ID>/config.py` + bagian laporan |
| 4 | Hasil analisis | `results/analysis/uci<ID>/` (JSON), `results/tables/uci<ID>_*.tex|csv` |
| 5 | Skrip GNUPlot | `gnuplot/uci<ID>_*.gp` (memanggil `load 'gnuplot/style.gp'`) |
| 6 | Figur final (PDF) | `results/figures/uci<ID>_*.pdf` |
| 7 | Laporan individual | `report/individual_<ID>/` (IEEEtran, ≤ 12 hal.) |
| 8 | Referensi | `report/individual_<ID>/references.bib`; gabungan memakai `report/group/references.bib` |
| 9 | Cara menjalankan | satu perintah: `python src/main.py <ID>` (atau skrip setara) |

## 2. Standar format
- **Penamaan berkas:** `uci<ID>_<topik>_<deskripsi>.<ext>`, huruf kecil, `_` sebagai pemisah. Contoh: `uci308_part4_results.json`.
- **Kanal:** 1-indeks (`ch1`…`ch16`), urutan tipe sensor mengikuti halaman resmi UCI masing-masing dataset.
- **Variabel kode:** `snake_case`; satuan di akhiran bila ambigu (`time_s`, `conc_ppm`, `fs_hz`).
- **Konstanta eksperimen:** hanya di `config.py`, dengan komentar sumber (dosen / paper / pengukuran). `SEED = 2026`.
- **Tabel:** LaTeX `booktabs`, dihasilkan dari JSON oleh kode (bukan diketik); caption di atas tabel.
- **Grafik:** GNUPlot saja; `pdfcairo`, font Arial 8; lebar kolom 3.45 in, lebar penuh 7 in; label sumbu + satuan; legenda tidak menutup data; `D = 'results/analysis/gp/'` untuk jalur data.
- **Sitasi:** BibTeX, kunci `namabelakang_tahun` (mis. `fonollosa_2015`); DOI wajib; dataset dikutip sebagai `@misc` dengan DOI UCI.
- **Skema JSON hasil:** ikuti Lampiran A dokumen dosen (`part2_metrics.json`, `part3_results.json`, `part4_results.json`); kunci tambahan dipisah ke `*_meta.json` agar penilai tidak tersandung.
- **Reprodusibilitas:** `requirements.txt` bersama; tidak ada path absolut; data mentah tidak di Git (unduh sesuai README; hash di dokumentasi dataset).
- **Integritas:** semua angka di laporan berasal dari JSON/CSV hasil kode; dilarang menyalin angka dari dokumen lain tanpa verifikasi ulang.

## 3. Mekanisme penggabungan
1. Setiap anggota membuat cabang Git `uci<ID>` dan hanya mengubah berkas berawalan `uci<ID>_`/foldernya sendiri.
2. `integration/comparison/comparison_template.csv` diisi tiap anggota untuk kolomnya (hanya nilai terukur; sisanya `TBD`).
3. `report/group/` menggabungkan bagian 7–9 (analisis per dataset) dan menulis bagian 10 (perbandingan) sebagai sintesis, bukan tempel.
4. Sebelum merge: `pytest tests/`, jalankan ulang skrip GNUPlot, kompilasi `report/group/main.tex`, cek `docs/FINAL_QA_REPORT.md`.

## 4. Status saat ini
| Dataset | Status | Bukti |
|---|---|---|
| 322 | Selesai (lihat `docs/FINAL_QA_REPORT.md`) | repo ini |
| 308 | Template saja | `integration/dataset_308/README.md` |
| 270 | Template saja | `integration/dataset_270/README.md` |

Bagian dokumen dosen yang jatuh ke anggota lain: 1.6 dan Bagian 4 (UCI 308, `part4_results.json`), bonus (UCI 270).
