import numpy as np
import preprocessing as pp
import signal_processing as sp


def test_timestamp_report_counts_dup_and_skipped():
    t = np.array([0.00, 0.01, 0.01, 0.03, 0.04, 0.10])   # dup 1, skip 1 (0.01->0.03), skip 5 (0.04->0.10)
    r = pp.timestamp_report(t)
    assert r["dup_stamps"] == 1 and r["skipped_stamps"] == 1 + 5 and r["max_gap_s"] == 0.06


def test_uniform_grid_interp_and_zoh():
    t = np.array([0.0, 0.01, 0.01, 0.03, 0.04])
    g = pp.UniformGrid(t)
    x = np.array([0.0, 1.0, 3.0, 3.0, 4.0])            # dup di 0.01 -> rata-rata 2.0
    y = g.sensor(x)
    assert np.allclose(y, [0, 2, 2.5, 3, 4] ) or np.allclose(y[[0, 1, 3, 4]], [0, 2, 3, 4])
    sp_ = g.setpoint(np.array([5.0, 5.0, 5.0, 7.0, 7.0]))
    assert sp_[0] == 5.0 and sp_[-1] == 7.0


def test_decimation_keeps_dc_and_kills_40hz():
    n = 100 * 3000
    tt = np.arange(n) / 100.0
    x = 10.0 + np.sin(2 * np.pi * 0.01 * tt) + 5 * np.sin(2 * np.pi * 40.3 * tt)
    y = pp.decimate_chain(x)
    mid = y[300:-300]
    clean = 10.0 + np.sin(2 * np.pi * 0.01 * np.arange(len(y)) )
    assert abs(mid.mean() - 10.0) < 0.05
    assert np.abs(mid - clean[300:-300]).max() < 0.05          # tone 40 Hz tidak lolos (aliasing ditekan)
    naive = x[::100][300:-300]
    assert np.abs(naive - clean[300:-300]).max() > 1.0          # tanpa filter: teralias


def test_fir_meets_spec():
    for i, st in enumerate(pp.STAGES):
        h = pp.stage_taps(i)
        f, db = sp.freq_response(h, st["fs"])
        assert np.abs(db[f <= st["fp"]]).max() < 0.01
        assert db[f >= st["fstop"]].max() < -75
        assert abs(h.sum() - 1) < 1e-12 and np.allclose(h, h[::-1])
