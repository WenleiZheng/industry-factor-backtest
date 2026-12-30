import numpy as np
import pandas as pd

from indmom import backtest as bt
from indmom import stats


def make(n_t=80, n_i=20, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.period_range("2000-01", periods=n_t, freq="M")
    return pd.DataFrame(rng.normal(0.01, 0.05, (n_t, n_i)), index=idx, columns=[f"i{k}" for k in range(n_i)])


def test_signal_uses_only_past_and_skips_month():
    r = make()
    s = bt.momentum_signal(r, 12, 1)
    t = 30
    # row t is known at the end of month t; the window skips month t and covers t-11 .. t-1
    expected = (1 + r.iloc[t - 11:t]).prod() - 1
    assert np.allclose(s.iloc[t], expected)
    # changing the return of month t must not change the signal at t
    r2 = r.copy(); r2.iloc[t] += 1.0
    assert np.allclose(bt.momentum_signal(r2).iloc[t], s.iloc[t])


def test_weights_sum_to_zero_and_gross_one():
    r = make()
    w = bt.weights(bt.momentum_signal(r), n_side=5)
    live = w[w.abs().sum(axis=1) > 0]
    assert np.allclose(live.sum(axis=1), 0)
    assert np.allclose(live.abs().sum(axis=1), 2.0)


def test_no_lookahead_in_run():
    r = make()
    w = bt.weights(bt.momentum_signal(r), n_side=5)
    base = bt.run(r, w).gross
    r2 = r.copy(); r2.iloc[-1] += 5.0  # a shock in the last month cannot change earlier returns
    assert np.allclose(bt.run(r2, w).gross.iloc[:-1], base.iloc[:-1])


def test_perfect_foresight_signal_wins_and_reverse_loses():
    r = make()
    good = bt.run(r, bt.weights(r.shift(-1).fillna(0), 5).copy()) # uses next month's return as the signal
    # weights at t come from returns of month t+1 -> after the 1-month lag they earn exactly that return
    assert good.gross.mean() > 0.05
    bad = bt.run(r, -bt.weights(r.shift(-1).fillna(0), 5))
    assert np.isclose(bad.gross.mean(), -good.gross.mean())


def test_costs_scale_with_turnover():
    r = make()
    w = bt.weights(bt.momentum_signal(r), 5)
    a, b = bt.run(r, w, 0), bt.run(r, w, 20)
    assert np.allclose(a.gross, b.gross)
    assert np.allclose(b.cost, b.turnover * 20 / 1e4)
    assert (b.net <= a.net + 1e-15).all()


def test_turnover_counts_drift():
    idx = pd.period_range("2000-01", periods=3, freq="M")
    r = pd.DataFrame({"a": [0.0, 0.2, 0.0], "b": [0.0, -0.1, 0.0]}, index=idx)
    w = pd.DataFrame({"a": 1.0, "b": -1.0}, index=idx)  # same target every month
    out = bt.run(r, w)  # first position is held in 2000-02
    # capital grows by 30%; the legs drift to 1.2/1.3 and -0.9/1.3 and must be traded back to 1 and -1
    assert np.isclose(out.turnover.iloc[-1], abs(1 - 1.2 / 1.3) + abs(-1 + 0.9 / 1.3))


def test_ols_nw_recovers_coefficients():
    rng = np.random.default_rng(1)
    X = pd.DataFrame(rng.normal(size=(5000, 2)), columns=["a", "b"])
    y = pd.Series(0.3 + 1.5 * X.a - 0.5 * X.b + rng.normal(size=5000) * 0.1)
    res = stats.ols_nw(y, X)
    assert np.allclose(res.coef.to_numpy(), [0.3, 1.5, -0.5], atol=0.01)


def test_ols_nw_matches_ols_se_when_lags_zero_and_iid():
    rng = np.random.default_rng(2)
    X = pd.DataFrame(rng.normal(size=(4000, 1)), columns=["x"])
    y = pd.Series(1 + 2 * X.x + rng.normal(size=4000))
    se0 = stats.ols_nw(y, X, lags=0).se["x"]
    se6 = stats.ols_nw(y, X, lags=6).se["x"]
    assert abs(se0 - 1 / np.sqrt(4000)) < 0.005 and abs(se6 - se0) / se0 < 0.15


def test_perf_drawdown():
    r = pd.Series([0.1, -0.5, 0.2])
    p = stats.perf(r)
    assert np.isclose(p["max_drawdown"], -0.5)
    assert np.isclose(stats.perf(pd.Series([-0.2, 0.1]))["max_drawdown"], -0.2)
