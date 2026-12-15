# Laporan QA Akhir — EAS UCI 322

Tanggal: 2026-12-15. Setiap baris di bawah memuat bukti yang benar-benar dijalankan. Status: **VERIFIED** = dijalankan dan hasil dicek; **COMPLETED** = dibuat, belum ada pemeriksaan independen; **NEEDS INPUT** = butuh data/keputusan pengguna; **NOT TESTED** = tidak dijalankan.

## 1. Ringkasan tabel
| Component | Test | Result | Evidence | Status |
|---|---|---|---|---|
| Python | `pytest tests -q` | 17 lulus, 0 gagal | log pytest (5.3 s); 4 berkas tes | VERIFIED |
| Python | Eksekusi pipeline | `validate`, `part1`, `part2`, `part3`, `eda`, `export` semuanya selesai tanpa error | `results/analysis/*.json`, `part{2,3}_run.log` | VERIFIED |
| Python | Algoritma buatan sendiri vs SciPy | Welch: galat relatif ≤ 5e-13 (3 kanal); koef. SG = `savgol_coeffs` (≤1e-12); desimasi vs `scipy.signal.decimate`: galat maks 0.71 dari rentang 1800 (0.040 %) | `part1_metrics.json`, `tests/test_analysis.py` | VERIFIED |
| Python | Determinisme | `part3` dijalankan dua kali (tunda sama): semua angka grid identik pada ketelitian yang dilaporkan | log dua run | VERIFIED (mesin ini, CPU) |
| Dataset | Integritas data mentah | SHA-256 `ethylene_CO.txt` dan `ethylene_methane.txt` cocok dengan `SHA256SUMS.txt` setelah semua pengolahan | `results/analysis/qa_checks.json` | VERIFIED |
| Dataset | Struktur | 4.208.261 / 4.178.504 baris, 19 kolom, 0 NaN; cocok dengan angka dosen | `validation_uci322.json` | VERIFIED |
| Dataset | Jejak data turunan | cache 1 Hz di `data/processed/`; parameter di `src/config.py` | git ls-files | VERIFIED |
| GNUPlot | Eksekusi semua skrip | 11/11 `gnuplot/fig_*.gp` berhasil → 11 PDF di `results/figures/` (dihapus dahulu, dibuat ulang lewat `main.py export`) | `qa_checks.json` (`every_gp_has_pdf: true`) | VERIFIED |
| GNUPlot | Kualitas visual | Tiap figur diperiksa dengan model visi (render PNG) dan diperbaiki: legenda menutupi data (overview, p1sim, step), label Nyquist ambigu (psd), teks heatmap, jendela figur P2 (etilena nol) | riwayat perbaikan di git | COMPLETED (pemeriksaan visual oleh AI, bukan manusia) |
| GNUPlot | Tidak ada Matplotlib untuk grafik final | `matplotlib_used: false` pada `src/` | `qa_checks.json` | VERIFIED |
| LaTeX | Kompilasi laporan individual | `main.pdf` 9 halaman (batas 12), 0 sitasi hilang, 0 `??`, 0 overfull > 10 pt | `qa_checks.json`, `main.log` | VERIFIED |
| LaTeX | Template laporan kelompok | `report/group/main.pdf` terkompilasi (1 hlm, semua bagian placeholder) | berkas PDF | VERIFIED |
| LaTeX | Isi vs hasil | Semua angka di teks/tabel dibuat dari JSON (`results/tables/numbers.tex`); teks naratif dibaca ulang terhadap `show_p3.py` | `numbers.tex` | COMPLETED (perlu baca ulang oleh pengguna) |
| Skema | Lampiran A dokumen dosen | `part2_metrics.json` (kunci + panjang), `part3_results.json` (15 kunci `<frac>_<λ>` + `physics_only`, seeds [2026,2027,2028]) sesuai; metadata dipisah ke `part3_meta.json` | `qa_checks.json` | VERIFIED (format kunci `1.0_0.0` adalah tafsiran; contoh dosen tidak merinci format) |
| GitHub | Audit repositori lokal | 1 commit (`edba373`), 119 berkas, 0 berkas data mentah/venv/PDF berlisensi ter-track, tanpa remote | `git ls-files`, `git remote -v` kosong | VERIFIED |
| GitHub | Credential | tidak ada token/kunci di repositori (tidak ada konfigurasi akun disimpan) | grep manual berkas teks | VERIFIED |
| GitHub | Push | **Tidak dilakukan** (butuh persetujuan pengguna) | — | NEEDS APPROVAL |
| Reproduksi | Klon bersih → `README` → hasil | **Tidak diuji** pada klon bersih; tiap tahap dijalankan terpisah di working copy | — | NOT TESTED |

## 2. Masalah yang ditemukan dan diperbaiki selama QA
| # | Masalah | Dampak | Tindakan |
|---|---|---|---|
| 1 | **Kebocoran data uji ke hiperparameter**: tunda transport (CO 16 s) dihitung dari median seluruh rekaman (termasuk rentang uji), padahal dipakai untuk membuat label dan model P1/P2 | Melanggar aturan "label uji tidak boleh dipakai"; dampak kecil | Dihitung ulang hanya dari rentang latih → CO 15 s, etilena 18 s; Bagian 2, 3, dan semua tabel/figur dijalankan ulang; kesimpulan kualitatif tidak berubah, beberapa angka bergeser (mis. RMSE CO label penuh 38.2 → 38.5 ppm) |
| 2 | Teks laporan menyatakan "tanpa fisika terbaik" untuk etilena pada label penuh | Salah setelah run ulang (λ=1e-3 sedikit lebih baik, di dalam sd) | Teks ditulis ulang; λ terpilih validasi dan nilai lag kini diambil dari JSON |
| 3 | Legenda `key above` pada multiplot menumpuk di satu tempat | Figur tak terbaca | Diganti `key at graph …` per panel |
| 4 | Jendela figur P2 (30000–31200 s) memiliki etilena = 0 | Kurva "sebenarnya" tak terlihat | Jendela dipilih otomatis berdasar variasi set point |
| 5 | Pemisah ribuan titik membingungkan dengan desimal titik | Angka ambigu | Spasi tipis LaTeX |
| 6 | Nama makro berisi angka (`\NTestGt08`), `central_diff` dengan underscore, math bersarang pada `\ValLam…` | Gagal kompilasi | Diperbaiki; kompilasi bersih |
| 7 | Kanal 2 diasumsikan rusak di kedua berkas | Salah untuk etilena–metana | Diukur: sehat di metana; dikeluarkan hanya di etilena–CO |

## 3. Keterbatasan dan hal yang belum selesai
1. **Kit starter dosen tidak tersedia**: fungsi `chamber_response`, `MOXArray.simulate`, `MOXArray.residual` dibuat menurut uraian PDF-EAS; tanda tangan tidak dijamin identik (penilai mengimpor kit) — **NEEDS INPUT**.
2. **Referensi [2] Karniadakis dan [7] Savitzky–Golay**: PDF tidak dibuka (ITS tidak berlangganan); dikutip dari daftar dosen tanpa mengutip isi. Referensi [1], [3], [4], [5], [6], [8] dibaca nyata (hanya [1], [3], [4], [8] yang dikutip isi/faktanya secara langsung; [4]–[6] sebagai dataset saudara).
3. **Hanya UCI 322** yang dikerjakan: Bagian 1.6, Bagian 4 (308), bonus (270) milik anggota lain; `integration/` berisi template saja.
4. **Nama anggota 2 dan 3, kontribusi, tenggat, presentasi**: tidak diketahui sistem — **NEEDS INPUT**. Penulis laporan individual dan tabel kontribusi README hanya memuat pengguna.
5. **Pernyataan penggunaan AI** di laporan adalah draf; pengguna harus memastikannya sesuai kenyataan dan memahami kodenya sebelum presentasi.
6. **Lisensi**: master prompt V5 menyebut CC BY 4.0; tidak terverifikasi (field API kosong; halaman UCI membatasi pada riset).
7. P2 hanya 3 seed; hiperparameter MLP tidak dituning; satu rekaman; drift sensor menimpa uji; label konsentrasi chamber diturunkan dari model, bukan terukur.
8. Cek visual figur dan halaman laporan dilakukan oleh model visi (resolusi rendah), bukan manusia.

## 4. Panduan reproduksi
Lihat `README.md` (instalasi → `python src/main.py all` → `cd report/individual` → pdflatex/bibtex). Estimasi total ±15 menit CPU.

## 5. Status GitHub
Repositori **lokal saja**: 1 commit, tanpa remote. Tidak ada push. Untuk mempublikasikan: buat repositori kosong di GitHub lalu `git remote add origin <url>` dan `git push -u origin master` — **setelah persetujuan eksplisit pengguna**.
