# Audit Lingkungan (Fase 0) — diperbarui untuk V5.0, 2026-12-15

| Item | Hasil audit (dijalankan) | Status |
|---|---|---|
| OS | Windows 11 (build 26200). Tool terminal Hermes = git-bash (MSYS); PowerShell tersedia. Kode proyek tidak bergantung shell (`pathlib`) | OK |
| Python proyek | 3.12.10 di `.venv` (dibuat dengan `uv`; Python global tidak diubah) | OK |
| Paket di `.venv` | numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, **torch 2.15.0+cpu**, pytest 9.2.0 (`requirements.txt`) | OK |
| Paket di Python 3.12 global (hanya dipakai untuk QA PDF) | pymupdf (tidak ada di `.venv`) | OK |
| GNUPlot | 6.0 patchlevel 3 (`C:\Program Files\gnuplot\bin`); terminal `pdfcairo` bekerja; font Helvetica tidak ada → Arial | OK |
| LaTeX | MiKTeX 25.4, pdfTeX 4.21, bibtex, kelas `IEEEtran` tersedia | OK |
| Git / GitHub CLI | git 2.56.1.windows.1; gh 2.106.0 (status login **tidak diperiksa**, tidak dipakai) | OK |
| uv | terpasang | OK |
| Disk | D: ±258 GB bebas | OK |
| RAM | 16 GB total; saat audit hanya ±2.6 GB bebas → berkas teks UCI 322 (±640 MB) dibaca per chunk, cache `.npy` di `data/intermediate/` | Kendala (tertangani) |

## Kendala kompatibilitas
1. Master prompt meminta PowerShell sebagai terminal utama; tool Hermes memakai bash. Dampak: nol (tidak ada skrip `.sh`/`.ps1` di repositori; README memakai sintaks PowerShell).
2. Server UCI memutus unduhan 322 dan tidak mendukung *resume*; berkas akhirnya diunduh manual oleh pengguna dan diverifikasi SHA-256.
3. Elsevier/ScienceDirect memblokir browser headless dan `curl`; 6 dari 8 PDF referensi diberikan pengguna (lewat VPN ITS). [2] Karniadakis dan [7] Savitzky–Golay tidak tersedia (ITS tidak berlangganan).
4. Kit starter dosen tidak ada di mesin.
5. `execute_code`/heredoc diblokir saat turn dimulai dari notifikasi proses background (kebijakan persetujuan Hermes); tidak berdampak pada proyek.

## Proyek lama (tidak diubah)
`D:\Semester 5\1. Sistem Pengolahan Sinyal\Tugas\{1,2,3,project}` dan `D:\Semester 5\results\{enose_*, sps_enose}`: hanya diidentifikasi.

## Rekomendasi
Pakai `.venv` proyek; jangan menginstal paket ke Python global; data mentah di luar Git; PDF referensi berlisensi di luar Git.
