import numpy as np
import scipy.stats as st
from feature_extraction import time_features


def test_time_features_match_scipy():
    x = np.random.default_rng(0).gamma(2.0, 3.0, 5000)
    f = time_features(x)
    assert np.isclose(f["skew"], st.skew(x)) and np.isclose(f["kurt"], st.kurtosis(x, fisher=False))
    assert np.isclose(f["std"], x.std(ddof=1)) and np.isclose(f["rms"], np.sqrt((x ** 2).mean()))
    assert f["p2p"] == x.max() - x.min() and np.isclose(f["var"], f["std"] ** 2)


def test_constant_signal():
    f = time_features(np.full(10, 3.0) + np.arange(10) * 0)
    assert f["mean"] == 3 and f["p2p"] == 0 and f["rms"] == 3
