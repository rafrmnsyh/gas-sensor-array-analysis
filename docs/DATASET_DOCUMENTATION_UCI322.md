# Dokumentasi Dataset — UCI 322 *Gas Sensor Array under Dynamic Gas Mixtures*

Status: **VERIFIED** untuk metadata dan angka pada berkas (dijalankan: `src/data_validation.py`, `src/analysis.py`). Seluruh nilai bertanda ✔ dihitung dari berkas mentah.

## 1. Identitas dan sumber
| Item | Nilai | Sumber diperiksa |
|---|---|---|
| Nama | Gas sensor array under dynamic gas mixtures | halaman UCI + API |
| Pembuat | Jordi Fonollosa | UCI API (`creators`) |
| DOI | 10.24432/C5WP4C | UCI API (`dataset_doi`) |
| Donasi / pembaruan | 3/19/2015; last updated 20 Mar 2015 | halaman UCI + API |
| URL | https://archive.ics.uci.edu/dataset/322/gas | dibuka (web_extract) |
| Jenis | Multivariate, Time-Series; tugas Classification/Regression | halaman UCI |
| Instans / fitur (tercantum UCI) | 4.178.504 / 19; missing values: tidak | halaman UCI |
| Lisensi | **Field `license` pada API UCI kosong.** Teks halaman: *"The data set can be used exclusively for research purposes. Commercial purposes are fully excluded."* | API + halaman UCI |

**Perbedaan dengan master prompt V5.0:** V5 menulis lisensi CC BY 4.0. Hal itu **tidak dapat diverifikasi** dari sumber yang diperiksa (field lisensi kosong; teks halaman membatasi pada penelitian). Dokumen ini memakai teks halaman UCI. Atribusi sumber tetap wajib (lihat daftar referensi).

## 2. Eksperimen (dari halaman UCI dan paper [3])
- Dua campuran dinamis di udara: etilena+CO dan etilena+metana; tiap campuran direkam kontinu ±12 jam.
- Larik 16 sensor MOX Figaro, 4 tipe × 4 unit. **Urutan kanal (resmi UCI):** ch1–2 TGS2602, ch3–4 TGS2600, ch5–6 TGS2610, ch7–8 TGS2620, ch9–10 TGS2602, ch11–12 TGS2600, ch13–14 TGS2610, ch15–16 TGS2620.
- Tegangan pemanas konstan 5 V; konduktivitas dicuplik 100 Hz (DAQ NI PCI-6023E, paper [3] hlm. 4); chamber 60 ml; aliran sampel konstan 300 ml/min.
- Set point konsentrasi diganti pada waktu acak (selang 80–120 s) ke level acak; semua transisi (naik, turun, ke nol) tersedia. Pola tetap ditambahkan di awal, akhir, dan ±tiap 10.000 s.
- Rentang konsentrasi menurut UCI: etilena 0–20 ppm, CO 0–600 ppm, metana 0–300 ppm. Pembacaan → kΩ: 40.000/S_i.

## 3. Struktur berkas
| Berkas | Ukuran (B) | SHA-256 | Baris data ✔ | Kolom ✔ |
|---|---|---|---|---|
| `ethylene_CO.txt` | 642.945.087 | `eb979ebf40f22bb7206b4fdd335fad6da51ad0289d2a37fdb1fff2f6e425487e` | **4.208.261** | 19 |
| `ethylene_methane.txt` | 638.311.247 | `a00f383f2734850cf61370dc687cb09e9b400648549567a2f6a43e5c6a99aaf2` | **4.178.504** | 19 |

Kolom: (1) waktu (s), (2) set point CO atau metana (ppm), (3) set point etilena (ppm), (4–19) 16 sensor. **Urutan kolom 2 berbeda antar berkas**; header berbeda ("CO conc" vs "Methane conc"), maka `data_loader.parse_header` membaca nama dari header. Jumlah baris UCI (4.178.504) hanya cocok dengan berkas metana; berkas etilena–CO memiliki 4.208.261 baris (sama dengan angka dosen).

## 4. Hasil verifikasi data aktual (✔ = dari kode)
| Pemeriksaan | etilena–CO | etilena–metana |
|---|---|---|
| NaN | 0 | 0 |
| Durasi | 11.69 jam (t maks. 42.087,55 s) | 11.61 jam (41.790,19 s) |
| Selisih waktu 0 | 122.672 | 104.950 |
| Selisih waktu 0,02 s | 122.684 | 104.928 |
| Waktu mundur / baris identik berurutan | 0 / 0 | 0 / 0 |
| Set point maks. gas-1 / etilena (ppm) | CO 533,33 / 20,0 | metana 296,67 / 20,0 |
| Kanal 2: persen sampel ≤ 0 | **19,83 %** (maks. 28.116,5) | 0 % |
| Kanal lain ≤ 0 | ≤ 0,007 % (transien pemanasan) | ≤ 0,004 % |

Catatan: (i) kanal 2 rusak **hanya pada etilena–CO**; (ii) jitter cap waktu adalah artefak pembulatan 2 desimal (tiap selisih 0 diimbangi satu selisih 0,02); (iii) CO maksimum terukur 533,33 ppm < 600 ppm nominal.

## 5. Keterbatasan
1. Sensor lambat → respons tidak sebanding dengan set point seketika (tunda efektif ±15–21 s per sensor, τ median ±9–84 s, lihat laporan).
2. Drift baseline: mis. ch9 naik ≈ +0,47 (satuan ln G) dari awal ke akhir rekaman; ch13/ch14 turun ≈ −0,17/−0,14 (`results/analysis/drift_diag.json`).
3. Tipe/unit sensor hanya ada satu rekaman per campuran; tidak ada ulangan eksperimen.
4. Tidak ada label konsentrasi aktual di chamber; yang tersedia hanya set point.
5. Penggunaan: riset non-komersial.

## 6. Referensi yang benar-benar diperiksa
1. UCI 322 — https://archive.ics.uci.edu/dataset/322/gas (dibuka); API https://archive.ics.uci.edu/api/dataset?id=322.
2. J. Fonollosa, S. Sheik, R. Huerta, S. Marco, *Reservoir computing compensates slow response of chemosensor arrays…*, Sens. Actuators B 215:618–629, 2015, doi:10.1016/j.snb.2015.03.028 — **PDF dibaca**.
3. A. Ziyatdinov et al., Sens. Actuators B 206:538–547, 2015, doi:10.1016/j.snb.2014.09.001 — PDF dibaca (dipakai untuk perbandingan, bukan dataset 322).
4. Dokumen EAS SPS (Ahmad Radhy), `Tugas/EAS/8aec2bd1-….pdf` — dibaca penuh.
Referensi [2] Karniadakis 2021 dan [7] Savitzky–Golay 1964 **tidak** dibuka (tidak ada akses); hanya dikutip berdasarkan metadata DOI dari daftar dosen.
