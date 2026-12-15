# Matriks Requirement EAS — UCI 322 (bagian milik pengguna)

Sumber utama: dokumen dosen `D:\Semester 5\1. Sistem Pengolahan Sinyal\Tugas\EAS\8aec2bd1-6565-4942-a8c9-17689f5ffc0a.pdf` (EAS SPS Ganjil 2026/2027, Ahmad Radhy; "PDF-EAS"), dan Master Prompt V5.0 ("V5").
Status: VERIFIED = dijalankan dan bukti ada; COMPLETED = dijalankan, belum ada verifikasi independen; N/A = bukan tanggung jawab pengguna (anggota lain); BLOCKED/NEEDS INPUT = butuh data dari pengguna.

## A. Ketentuan umum
| Requirement | Source | Implementation | Validation | Status |
|---|---|---|---|---|
| Kelompok 3 orang; tiap anggota 1 dataset (322/308/270) | V5 §2.2; PDF-EAS hal.1 (kelompok 3 orang) | Pengguna = UCI 322; integrasi di `integration/` | Dokumen panduan | VERIFIED |
| Laporan PDF ≤ 12 hal., IEEE 2 kolom, struktur Pendahuluan–Daftar Pustaka | PDF-EAS §7.1 | `report/individual/main.tex` (IEEEtran) | Kompilasi, jumlah halaman (lihat QA) | lihat QA |
| Kode + README + satu perintah per bagian | PDF-EAS §7.2 | `README.md`, `src/main.py {part1,part2,part3,...}` | Dijalankan | VERIFIED |
| JSON: `part2_metrics.json`, `part3_results.json` sesuai Lampiran A | PDF-EAS §7.3, Lamp. A | `results/analysis/` | Skema dicek di QA | lihat QA |
| Presentasi 10+5 menit | PDF-EAS §7.4 | Di luar cakupan otomatis | — | NEEDS INPUT (pengguna) |
| Pernyataan penggunaan alat AI dalam laporan | PDF-EAS §10 | Paragraf di laporan | Ada di PDF | lihat QA |
| Semua angka laporan dari kode; SEED = 2026; Part 3 rerata±sd 3 seed | PDF-EAS §6 | `config.SEED`, seed 2026/27/28 | JSON | VERIFIED |
| Label uji tidak dipakai latih/pilih λ/early stopping; validasi = 20 % akhir rentang latih | PDF-EAS §6 | `pinn.py` (val 19440–24000 s; uji ≥ 24000 s) | Tinjauan kode | VERIFIED |
| Algoritma Materi 1–3 ditulis sendiri; SciPy hanya verifikasi | PDF-EAS §6 | `signal_processing.py` | Tes vs SciPy (17 tes) | VERIFIED |
| Figur final via GNUPlot; laporan LaTeX | V5 §11–12 | `gnuplot/*.gp`, `report/` | Eksekusi ulang | lihat QA |
| Python ≥ 3.10, PyTorch ≥ 2.2 | PDF-EAS §6 | Py 3.12.10, torch 2.15.0+cpu (`.venv`) | `import torch` | VERIFIED |
| Kit starter (`eas_data.py`, `eas_physics.py`, `eas_pinn.py`) — nama fungsi tak boleh diubah | PDF-EAS §6, App. B | **Tidak tersedia** pada mesin | — | **NEEDS INPUT** (lihat risiko) |
| Tidak push GitHub tanpa persetujuan | V5 §15 | Repo lokal saja | `git remote -v` kosong | VERIFIED |

## B. Bagian 1 (20 %) — UCI 322 etilena–CO
| Requirement | Source | Implementation | Validation | Status |
|---|---|---|---|---|
| 1.1 Grid seragam 100 Hz; lapor cap duplikat & terlewat | PDF-EAS §5.1 | `preprocessing.UniformGrid`, `timestamp_report` | Angka cocok dosen (122.672 dup) | VERIFIED |
| 1.2 PSD Welch ≥ 3 kanal; f 99 % daya; garis interferensi; dampak desimasi tanpa filter | §5.1 | `analysis.part_1_1_to_1_3` (ch4, ch5, ch9) | Welch sendiri vs SciPy: galat rel. ≤ 1e-12 | VERIFIED |
| 1.3 FIR jendela, desimasi 100→10→1 Hz, respons magnitudo, banding `scipy.signal.decimate`, cache 1 Hz | §5.1 | `signal_processing.fir_lowpass`, `preprocessing.build_1hz_cache` | Redaman ≤ −79 dB; galat maks. vs SciPy dilaporkan | VERIFIED |
| 1.3 `eas_data.cache_322` | §5.1 | Digantikan `build_1hz_cache` (kit tak ada) | — | NEEDS INPUT |
| 1.4 Turunan SG; banding derau dengan beda hingga untuk dua ukuran jendela | §5.1 | `sg_filter`; w = 5/11/21 | Koef. SG = `savgol_coeffs`; tes polinomial | VERIFIED |
| 1.5 Deteksi set point, fit orde-1+tunda pada transisi terisolasi ≥ 75 s, median τ⁺/τ⁻/tunda per sensor, korelasi silang, bandingkan dengan τc = V/Q | §5.1 | `analysis.part_1_4_to_1_5` | 297 transisi terisolasi; tes fit | VERIFIED |
| 1.6 UCI 308: fb, Butterworth, Alf/Ahf | §5.1 | — | — | **N/A** (anggota 2) |
| Temuan data wajib ditangani: kanal 2 rusak, pemanasan < 1200 s, jitter, band sempit, satuan | §3.1 | Kanal 2 dikeluarkan, t < 1200 s dibuang, grid + FIR | `validation_uci322.json` | VERIFIED |

## C. Bagian 2 (25 %) — P1 identifikasi sistem
| Requirement | Source | Implementation | Validation | Status |
|---|---|---|---|---|
| 2.1 `chamber_response` (pers. 2), `MOXArray.simulate` (pers. 3) | §5.2 | `physics.py` | Tes: tunggal τ = 12 s, stabil | VERIFIED |
| 2.2 Multiple shooting, rentang latih [1200, 24000), uji [24000, akhir] | §5.2 | `pinn.train_p1` (W = 60) | Loss turun | VERIFIED |
| 2.3 R² latih/uji per sensor (free run re-init 1000 s), parameter, banding τ dengan 1.5 | §5.2 | `part2_metrics.json`, `tbl_sensors.tex` | — | VERIFIED |
| 2.4 Ablasi: τ simetris vs asimetris; dengan vs tanpa chamber; dua nilai W | §5.2 | `part2_metrics.json["ablation"]` (W = 30, 60, 120) | — | VERIFIED |
| 2.5 Potongan uji 1000 s; jelaskan sensor R² rendah | §5.2 | `fig_p1sim`, `drift_diag.json` | Penyebab terukur (drift baseline) | VERIFIED |

## D. Bagian 3 (30 %) — P2 masalah balik
| Requirement | Source | Implementation | Validation | Status |
|---|---|---|---|---|
| 3.1 `MOXArray.residual` (pers. 5), `part3`; label = blok 200 s berurutan | §5.3 | `physics.residual`, `pinn.run_part3`, `_blocks` | Tes residual = 0 pada keseimbangan | VERIFIED |
| 3.2 Grid fraksi {1, 0,1, 0,03} × λ {0, 1e-3, 1e-2, 1e-1, 1} × 3 seed; normalisasi residual dijelaskan | §5.3 | `part3_results.json` (45 konfigurasi) | — | VERIFIED |
| 3.3 Baseline: inversi fisika titik demi titik; jaringan data saja (λ = 0) | §5.3 | `physics_only`, λ = 0 | — | VERIFIED |
| 3.4 RMSE (ppm), R² per gas, tunda efektif (korelasi silang) | §5.3 | `metrics()` | — | VERIFIED |
| 3.5 Heatmap/tabel RMSE; plot 1200 s sebenarnya vs estimasi | §5.3 | `fig_heat`, `fig_p2est`, `tbl_part3.tex` | — | VERIFIED |
| 3.6 Diskusi kapan fisika membantu/merugikan; apakah residual dievaluasi pada masukan uji | §5.3 | Laporan §Diskusi; residual **hanya** pada masukan rentang latih | — | VERIFIED |

## E. Di luar tanggung jawab pengguna
| Requirement | Pemilik | Status |
|---|---|---|
| Bagian 1.6 dan Bagian 4 (UCI 308, `part4_results.json`) | Anggota 2 | N/A (template di `integration/dataset_308/`) |
| Bonus drift UCI 270 | Anggota 3 | N/A (template di `integration/dataset_270/`) |

## F. Asumsi dan keputusan yang tercatat
1. **Konflik V5 vs dokumen dosen:** V5 menggambarkan EDA/fitur; dosen mewajibkan PINN. Dosen menentukan nilai → PINN dikerjakan di atas kerangka V5 (persetujuan pengguna: "ikuti spesifikasi dosen penuh").
2. **Kebenaran dasar P2:** konsentrasi di chamber `c_chamber` = `chamber_response(set point, τc = 12 s, tunda 15/18 s)`; tunda diambil dari median fit Bagian 1.5 per gas. Dosen tidak mendefinisikan rujukan RMSE secara eksplisit. Tunda dihitung dari transisi rentang latih saja (CO 15 s; menghitung dari seluruh rekaman memberi 16 s) agar data uji tidak ikut menentukan hiperparameter.
3. **Euler eksplisit** pada Ts = 1 s dengan τ ≥ 1 s (τ = 1 + e^θ), memenuhi syarat stabil Ts < 2τ.
4. Kanal 2 dikeluarkan hanya pada berkas etilena–CO (di berkas metana kanal 2 sehat).
5. Lisensi: CC BY 4.0 (V5) tidak terverifikasi; dipakai teks halaman UCI.
