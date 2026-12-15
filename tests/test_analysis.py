import numpy as np
import scipy.signal as ss
import torch
import signal_processing as sp
from physics import MOXArray, chamber_response


def test_dft_naive_equals_numpy():
    x = np.random.default_rng(1).normal(size=64)
    assert np.allclose(sp.dft_naive(x), np.fft.fft(x))


def test_welch_matches_scipy():
    x = np.random.default_rng(2).normal(size=20000) + 3
    f, p, _ = sp.welch_psd(x, 100.0, 1024)
    _, ps = ss.welch(x, 100.0, window="hann", nperseg=1024, noverlap=512, detrend="constant")
    assert np.allclose(p, ps, rtol=1e-9)


def test_sg_coeffs_match_scipy_and_exact_on_quadratic():
    for m, p in ((2, 2), (5, 2), (10, 3)):
        c = sp.sg_coeffs(m, p, 1)
        assert np.allclose(c, ss.savgol_coeffs(2 * m + 1, p, deriv=1, use='dot'), atol=1e-12)
    t = np.arange(100.0); x = 0.3 * t ** 2 - 2 * t + 5
    d = sp.sg_filter(x, 5, 2, 1)
    assert np.allclose(d[10:-10], 0.6 * t[10:-10] - 2, atol=1e-9)


def test_xcorr_recovers_lag():
    rng = np.random.default_rng(3); a = rng.normal(size=2000); b = np.roll(a, 7)
    lags, r = sp.xcorr_fft(a, b, 30)
    assert lags[np.argmax(r)] == 7


def test_fit_step_recovers_params():
    t = np.arange(-10.0, 90.0); td, tau, D = 6.0, 15.0, 0.8
    y = 1.0 + D * (1 - np.exp(-np.clip(t - td, 0, None) / tau))
    td_hat, tau_hat, D_hat, r2 = sp.fit_step_first_order(t, y, 0.0, 1.0)
    assert abs(td_hat - td) <= 1 and abs(tau_hat - tau) / tau < 0.1 and abs(D_hat - D) < 0.05 and r2 > 0.99


def test_chamber_steady_state_and_time_constant():
    c = chamber_response(np.r_[np.zeros(50), np.ones(500)], 12.0, nd=3)
    assert abs(c[-1] - 1) < 1e-6 and c[52] == 0
    k = np.argmax(c > 1 - np.exp(-1))                  # 63.2 % setelah ~ tau (+ tunda)
    assert abs((k - 53) - 12) <= 1


def test_mox_simulation_stable_and_residual_zero_at_truth():
    m = MOXArray(np.array([7.0, 7.0]))
    cx = torch.full((1, 400), 2.0); ce = torch.full((1, 400), 0.5)
    y = m.simulate(torch.tensor([[7.0, 7.0]]), cx, ce)[0]
    assert torch.isfinite(y).all()
    yeq = m.y_eq(cx[0, :1], ce[0, :1])[0]
    assert torch.allclose(y[-1], yeq, atol=1e-3)           # menuju keseimbangan
    r = m.residual(torch.zeros(1, 2), yeq[None], cx[0, :1], ce[0, :1])
    assert torch.allclose(r, torch.zeros_like(r), atol=1e-6)
    assert (m.tau_up >= 1.0).all() and (m.tau_dn >= 1.0).all()
