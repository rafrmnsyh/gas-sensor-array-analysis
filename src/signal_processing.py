"""Algoritma pengolahan sinyal ditulis sendiri (Materi 1-3). SciPy hanya untuk verifikasi (di analysis.py/tests).

numpy.fft dipakai sebagai mesin FFT (konvolusi cepat, DFT, Welch); logika windowing, segmentasi,
rata-rata periodogram, desain FIR, desimasi, Savitzky-Golay, korelasi silang, dan fitting ditulis sendiri.
"""
from __future__ import annotations

import numpy as np


# ---------- FIR (metode jendela Kaiser) ----------
def _i0(x: np.ndarray) -> np.ndarray:
    """Fungsi Bessel orde-0 termodifikasi (deret pangkat) untuk jendela Kaiser."""
    x = np.asarray(x, float)
    s = np.ones_like(x)
    term = np.ones_like(x)
    for k in range(1, 60):
        term = term * (x / (2 * k)) ** 2
        s += term
    return s


def kaiser_window(n: int, beta: float) -> np.ndarray:
    m = np.arange(n)
    r = 2.0 * m / (n - 1) - 1.0
    return _i0(beta * np.sqrt(np.clip(1 - r * r, 0, None))) / _i0(np.array(beta))


def fir_lowpass(fc: float, fs: float, trans_hz: float, atten_db: float = 80.0) -> np.ndarray:
    """LPF linear-phase: sinc ideal x jendela Kaiser. Orde dari rumus Kaiser: N = (A-7.95)/(2.285*dw)."""
    dw = 2 * np.pi * trans_hz / fs
    n = int(np.ceil((atten_db - 7.95) / (2.285 * dw))) + 1
    n += (n % 2 == 0)                      # ganjil -> fasa linear tipe I, tunda bulat
    if atten_db > 50:
        beta = 0.1102 * (atten_db - 8.7)
    elif atten_db >= 21:
        beta = 0.5842 * (atten_db - 21) ** 0.4 + 0.07886 * (atten_db - 21)
    else:
        beta = 0.0
    m = np.arange(n) - (n - 1) / 2
    wc = fc / fs                           # siklus/cuplik
    h = 2 * wc * np.sinc(2 * wc * m) * kaiser_window(n, beta)
    return h / h.sum()                     # gain DC = 1


def fft_convolve_same(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    """Konvolusi linear via FFT, dipotong 'same' dan dikompensasi tunda grup (h simetris -> fasa nol)."""
    n = len(x) + len(h) - 1
    nfft = 1 << int(np.ceil(np.log2(n)))
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(h, nfft), nfft)[:n]
    s = (len(h) - 1) // 2
    return y[s:s + len(x)]


def freq_response(h: np.ndarray, fs: float, nfft: int = 1 << 15):
    H = np.fft.rfft(h, nfft)
    f = np.arange(nfft // 2 + 1) * fs / nfft
    return f, 20 * np.log10(np.maximum(np.abs(H), 1e-300))


def decimate_fir(x: np.ndarray, m: int, taps: np.ndarray) -> np.ndarray:
    return fft_convolve_same(x, taps)[::m]


# ---------- DFT / Welch ----------
def dft_naive(x: np.ndarray) -> np.ndarray:
    """DFT definisi O(N^2), dipakai di tes untuk memverifikasi numpy.fft."""
    n = len(x)
    k = np.arange(n)
    return np.exp(-2j * np.pi * np.outer(k, k) / n) @ x


def hann(n: int) -> np.ndarray:
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)       # periodik (spektral)


def welch_psd(x: np.ndarray, fs: float, nperseg: int, overlap: float = 0.5):
    """PSD satu sisi (satuan^2/Hz): rata-rata periodogram bersegmen, jendela Hann, detrend rata-rata."""
    step = int(nperseg * (1 - overlap))
    w = hann(nperseg)
    u = (w ** 2).sum()
    acc = np.zeros(nperseg // 2 + 1)
    cnt = 0
    for s in range(0, len(x) - nperseg + 1, step):
        seg = x[s:s + nperseg]
        seg = (seg - seg.mean()) * w
        acc += np.abs(np.fft.rfft(seg)) ** 2
        cnt += 1
    p = acc / (cnt * fs * u)
    p[1:-1 if nperseg % 2 == 0 else None] *= 2                    # satu sisi
    return np.arange(nperseg // 2 + 1) * fs / nperseg, p, cnt


def freq_below_power(f: np.ndarray, p: np.ndarray, frac: float = 0.99) -> float:
    c = np.cumsum(p[1:])                                           # abaikan DC
    return float(f[1:][np.searchsorted(c, frac * c[-1])])


# ---------- Savitzky-Golay ----------
def sg_coeffs(m: int, p: int, deriv: int = 0) -> np.ndarray:
    """Koefisien SG (2m+1 titik, polinom orde p) via kuadrat terkecil. Hasil untuk korelasi (bukan konvolusi) tertukar tanda."""
    k = np.arange(-m, m + 1)
    v = np.vander(k, p + 1, increasing=True).astype(float)
    pinv = np.linalg.pinv(v)
    fact = np.prod(np.arange(1, deriv + 1)) if deriv else 1.0
    return pinv[deriv] * fact                                      # koef. untuk korelasi: y[n]=sum c[j] x[n+j]


def sg_filter(x: np.ndarray, m: int, p: int, deriv: int = 0, dt: float = 1.0) -> np.ndarray:
    c = sg_coeffs(m, p, deriv)
    xp = np.pad(x, m, mode="reflect", reflect_type="odd")
    y = np.convolve(xp, c[::-1], mode="valid")
    return y / dt ** deriv


# ---------- korelasi silang ----------
def xcorr_fft(a: np.ndarray, b: np.ndarray, maxlag: int):
    """r[l] = sum a[n] b[n+l] (ternormalisasi); l>0 berarti b tertinggal dari a."""
    a = a - a.mean()
    b = b - b.mean()
    n = len(a) + len(b)
    nfft = 1 << int(np.ceil(np.log2(n)))
    r = np.fft.irfft(np.conj(np.fft.rfft(a, nfft)) * np.fft.rfft(b, nfft), nfft)
    lags = np.arange(-maxlag, maxlag + 1)
    out = r[lags % nfft] / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-30)
    return lags, out


# ---------- fit respons tangga orde satu + tunda ----------
def fit_step_first_order(t: np.ndarray, y: np.ndarray, t0: float, y0: float,
                         td_grid=None, tau_grid=None):
    """y(t)=y0 + D*(1-exp(-(t-t0-td)/tau)) untuk t>t0+td. Cari (td,tau) grid, D dari kuadrat terkecil. Kembalikan td,tau,D,R2."""
    td_grid = np.arange(0.0, 31.0, 1.0) if td_grid is None else td_grid
    tau_grid = np.geomspace(1.0, 200.0, 80) if tau_grid is None else tau_grid
    yy = y - y0
    s = np.clip(t[None, None, :] - t0 - np.asarray(td_grid)[:, None, None], 0, None)      # [td, 1, T]
    g = np.where(s > 0, 1 - np.exp(-s / np.asarray(tau_grid)[None, :, None]), 0.0)         # [td, tau, T]
    d = (g @ yy) / ((g * g).sum(-1) + 1e-30)
    e = ((yy[None, None, :] - d[..., None] * g) ** 2).sum(-1)
    i, j = np.unravel_index(np.argmin(e), e.shape)
    sst = float(((y - y.mean()) ** 2).sum()) + 1e-30
    return float(td_grid[i]), float(tau_grid[j]), float(d[i, j]), 1 - float(e[i, j]) / sst
