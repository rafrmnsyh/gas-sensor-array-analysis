# V4.0 → V5.0 Migration Audit — 2026-12-15

## 1. Perubahan ruang lingkup
| Aspek | V4.0 | V5.0 (berlaku) |
|---|---|---|
| Dataset milik pengguna | Semua tiga / UCI 308 (belum jelas) | **UCI 322 saja** |
| UCI 308 & 270 | Dikerjakan | **Tanggung jawab anggota lain**; hanya template/standar integrasi |
| Laporan | Satu laporan | Laporan individual 322 + template laporan kelompok |
| Shell | PowerShell | PowerShell (tool Hermes memakai bash; kode proyek netral lewat `pathlib`) |

Dasar ketaatan: dokumen dosen (`Tugas/EAS/8aec2bd1-…pdf`) menetapkan PINN + format IEEE ≤12 hal. V5.0 tidak menyebut PINN. **Lihat butir keputusan D1 di bagian 7.**

## 2. Proses aktif
| Proses | Status | Tindakan |
|---|---|---|
| curl unduh `uci322/d.zip` (background, `proc_75ee2ed1f6d9`) | Berjalan, ±31 MB, server tanpa dukungan resume | **Dipertahankan** (dibutuhkan V5). Tidak ada Hermes Gateway/9Router yang disentuh |
| Proses lain | Tidak ada | — |

## 3. Pekerjaan selesai
| Item | Bukti | Status |
|---|---|---|
| Audit lingkungan | `docs/ENVIRONMENT_AUDIT.md` | VERIFIED (perintah dijalankan) |
| Struktur repo + `git init` (0 commit) | `git status` | COMPLETED |
| Venv proyek `.venv` (Py 3.12): torch 2.15.0+cpu, numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, pytest | import berhasil | VERIFIED |
| Unduh UCI 308 (zip 4.790.478 B) dan UCI 270 (zip 10.118.308 B), diekstrak | `ls`, sha256 | COMPLETED |
| 6 dari 8 PDF referensi dosen di `docs/refs_pdf/` | judul + DOI dibaca dari teks PDF | VERIFIED |

## 4. File dibuat / diubah
Dibuat: `.gitignore`, `docs/ENVIRONMENT_AUDIT.md`, `docs/V4_TO_V5_MIGRATION_AUDIT.md`, `docs/refs_pdf/ref{1,3,4,5,6,8}_*.pdf`, `data/raw/uci{270,308,322}/`, `.venv/`, direktori kosong `src/ gnuplot/ report/ results/ tests/ data/{processed,intermediate}`.
Dimodifikasi: `.gitignore` (tambah `docs/refs_pdf/` agar PDF berlisensi tidak ter-push).
Dihapus: satu file uji `ref3_Fonollosa2015.pdf` buatan saya sendiri (isinya HTML 403, bukan PDF). Tidak ada file pengguna dihapus. Proyek lama (`Tugas/{1,2,3,project}`, `results/{enose_*,sps_enose}`) **tidak disentuh**.

## 5. Status per item V4 pada V5
| Item | Keputusan |
|---|---|
| Data UCI 308/270 di `data/raw/` | **Dipertahankan sebagai referensi saja**; tidak dianalisis (milik anggota lain). Dikeluarkan dari git lewat `.gitignore` (`data/raw/`) |
| Verifikasi 308/270 (rencana V4) | **Dibatalkan** |
| Referensi [4] Ziyatdinov | Tetap berguna untuk tabel perbandingan lintas-dataset; bukan fokus |
| Referensi [3] Fonollosa 2015, [1] Raissi 2019, [8] Gustafsson | Tetap inti untuk UCI 322 |
| `docs/DATASET_DOCUMENTATION.md` (V4) | Diganti `docs/DATASET_DOCUMENTATION_UCI322.md` |
| Nama repo/struktur | Tambah `integration/`, `report/individual/`, `report/group/` |

## 6. Risiko
1. Unduhan 322 rapuh (reset koneksi, tanpa resume). Mitigasi: percobaan ulang otomatis + `unzip -t`.
2. RAM bebas ±2,6 GB saat audit. File 322 ±600 MB teks dibaca per chunk, cache ke Parquet/npy.
3. Referensi [2] Karniadakis dan [7] Savitzky–Golay belum ada PDF; dikutip dari metadata DOI saja, tanpa kutipan isi.
4. Kit starter dosen (`eas_data.py` dst.) tidak tersedia; nama fungsi grader tidak bisa dipatuhi sampai kit ada.
5. Kontribusi anggota tidak boleh diisi tanpa data pengguna.

## 7. Keputusan terbuka
- **D1 (kritis):** PDF dosen mewajibkan P1/P2 (identifikasi sistem + masalah balik) pada UCI 322 (bobot 25% + 30% + Bagian 1 sebagian). V5 hanya menyebut EDA/sinyal. Asumsi kerja saya: **kerjakan tuntutan dosen untuk 322** (Bagian 1.1–1.5, 2, 3) di atas kerangka V5, karena nilai ditentukan dosen. Berhenti dan tanyakan jika ini salah.
- D2: kit starter dosen.
- D3: tenggat dan identitas anggota.

## 8. Rekomendasi lanjutan
Urutan: (1) unduhan 322 selesai → hash + ekstrak; (2) `DATASET_DOCUMENTATION_UCI322.md` + `EAS_REQUIREMENT_MATRIX.md`; (3) loader chunked + validasi (temuan dosen: kanal 2 rusak, jitter cap waktu, pemanasan <1200 s); (4) cache 1 Hz; (5) EDA; (6) Bagian 1–3; (7) GNUPlot; (8) laporan; (9) integrasi.

---
## 9. Pembaruan akhir (setelah eksekusi V5.0)
| Item V4/V5 | Hasil akhir |
|---|---|
| Unduhan UCI 322 oleh agen | Dihentikan (curl terputus berulang, server tanpa resume); pengguna mengunduh manual → 2 berkas diverifikasi SHA-256 |
| Kode, hasil, figur, laporan UCI 322 | Selesai: lihat `docs/FINAL_QA_REPORT.md` (17 tes lulus; 11 figur GNUPlot; laporan 9 halaman) |
| Verifikasi 308/270 | Dibatalkan sesuai V5 (data tetap di `data/raw/`, tidak dianalisis, tidak di Git) |
| Referensi | 6 dari 8 PDF dibaca; [2] dan [7] tidak tersedia |
| Konflik V5 vs dosen (D1) | Diputuskan pengguna: ikuti spesifikasi dosen penuh |
| Perubahan terhadap V4 | `docs/DATASET_DOCUMENTATION.md` (V4) → `DATASET_DOCUMENTATION_UCI322.md`; tunda model diubah ke nilai dari rentang latih (15/18 s) setelah QA menemukan kebocoran data uji |
| Keputusan D2/D3 | **Masih terbuka**: kit starter dosen, nama anggota, tenggat |
