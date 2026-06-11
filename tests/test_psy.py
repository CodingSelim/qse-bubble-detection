"""Validation tests for the PSY/GSADF engine.

The engine must (a) NOT flag a pure random walk, (b) strongly flag a series with an
embedded mildly-explosive bubble, and (c) date-stamp that bubble near its true location.
"""
import numpy as np
import pytest

from prediction.methods.psy import default_min_window, run_psy


def _random_walk(n, seed):
    rng = np.random.default_rng(seed)
    return np.cumsum(rng.standard_normal(n))


def _bubble_series(n, start, end, phi, seed, collapse=True):
    """Evans-style bubble: random walk with a mildly-explosive segment
    y_t = phi*y_{t-1}+e in [start,end), followed by a collapse back toward the
    pre-bubble level (the price correction that terminates a real bubble)."""
    rng = np.random.default_rng(seed)
    e = rng.standard_normal(n)
    y = np.zeros(n)
    pre_level = 0.0
    collapse_len = max(2, (end - start) // 3)
    for t in range(1, n):
        if start <= t < end:
            if t == start:
                pre_level = y[t - 1]
            y[t] = phi * y[t - 1] + e[t]
        elif collapse and end <= t < end + collapse_len:
            # linear mean-reversion of the run-up back to pre-bubble level
            frac = (t - end + 1) / collapse_len
            target = (1 - frac) * y[end - 1] + frac * pre_level
            y[t] = target + e[t]
        else:
            y[t] = y[t - 1] + e[t]
    return y


def test_min_window_rule():
    # PSY rule of thumb sanity
    assert default_min_window(100) == int(np.floor((0.01 + 1.8 / 10) * 100))
    assert default_min_window(4000) > 50


def test_random_walk_not_flagged():
    """A pure random walk should not produce a significant GSADF at 95%."""
    y = _random_walk(400, seed=7)
    res = run_psy(y, n_boot=199, seed=1)
    assert not res.gsadf_significant, f"false positive: gsadf={res.gsadf:.3f} cv={res.gsadf_cv[0.95]:.3f}"


def test_explosive_series_flagged():
    """An embedded explosive bubble must be detected (GSADF >> 95% CV)."""
    y = _bubble_series(400, start=200, end=260, phi=1.06, seed=3)
    res = run_psy(y, n_boot=199, seed=1)
    assert res.gsadf_significant, f"missed bubble: gsadf={res.gsadf:.3f} cv={res.gsadf_cv[0.95]:.3f}"
    assert res.is_bubble.any(), "no period date-stamped"


def test_datestamp_locates_bubble():
    """With a realistic collapse, the date-stamped origination should be detected
    shortly after the true start (200) and the flag should clear after the crash."""
    y = _bubble_series(400, start=200, end=260, phi=1.07, seed=11, collapse=True)
    res = run_psy(y, n_boot=199, seed=1)
    flagged = np.where(res.is_bubble)[0]
    assert flagged.size > 0, "no bubble period date-stamped"
    origination = flagged[0]
    # detection lags true onset slightly (evidence must accumulate) but must be in-bubble
    assert 195 <= origination <= 255, f"origination off-target: {origination}"
    # the bulk of the flag should sit within the bubble + short detection lag, not the tail
    in_region = np.mean((flagged >= 195) & (flagged <= 290))
    assert in_region > 0.6, f"date-stamp off-target: frac_in={in_region:.2f} flagged={flagged}"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
