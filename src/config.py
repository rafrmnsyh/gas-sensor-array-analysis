"""Parameter eksperimen terpusat (semua nilai punya sumber: dokumen dosen EAS SPS atau hasil pengukuran)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTER = ROOT / "data" / "intermediate"
PROC = ROOT / "data" / "processed"
ANALYSIS = ROOT / "results" / "analysis"
GPDATA = ROOT / "results" / "analysis" / "gp"      # data .dat untuk GNUPlot
FIGS = ROOT / "results" / "figures"
TABLES = ROOT / "results" / "tables"
for _d in (INTER, PROC, ANALYSIS, GPDATA, FIGS, TABLES):
    _d.mkdir(parents=True, exist_ok=True)

SEED = 2026                     # dosen: SEED = 2026
FS_RAW = 100.0                  # Hz (dosen; diverifikasi: median dt = 0.01 s)
DT_RAW = 0.01
TAU_C = 12.0                    # s, V/Q = 60 ml / 300 ml/min (dosen, persamaan 2)
T_WARMUP = 1200.0               # s, data sebelum ini tidak dipakai latih (dosen)
T_TRAIN_END = 24000.0           # s, rentang latih [1200, 24000), uji [24000, akhir]
VAL_FRAC = 0.2                  # 20% terakhir rentang latih = validasi (dosen)
FAULTY_CH_CO = 2                # kanal 2 berkas etilena-CO rusak (diverifikasi, validation_uci322.json)
DATASET = "ethylene_CO"         # berkas utama Bagian 1-3 (dosen)
TAU_MIN = 1.0                   # s, batas bawah tau; Euler eksplisit stabil bila Ts < 2 tau
TS = 1.0                        # s, periode cuplik cache 1 Hz
