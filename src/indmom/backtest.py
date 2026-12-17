"""Cross-sectional industry momentum: signal, portfolio weights, returns, costs."""
import numpy as np
import pandas as pd


def momentum_signal(ret: pd.DataFrame, lookback: int = 12, skip: int = 1) -> pd.DataFrame:
    """Cumulative return over the `lookback - skip` months ending `skip` months before formation.

    Row t holds the signal known at the END of month t (uses returns up to month t - skip).
    Needs every month of the window to be present, otherwise NaN.
    """
    n = lookback - skip
    logr = np.log1p(ret)
    cum = logr.rolling(n, min_periods=n).sum().shift(skip)
    return np.expm1(cum)


def weights(signal: pd.DataFrame, n_side: int = 10, long_only: bool = False) -> pd.DataFrame:
    """Equal weight on the top `n_side` signals (+1/n) and bottom `n_side` (-1/n), formed per month.

    Row t is the weight chosen at end of month t, applied to returns of month t + 1.
    Months with fewer than 2 * n_side valid signals get no position.
    """
    w = pd.DataFrame(0.0, index=signal.index, columns=signal.columns)
    for t, row in signal.iterrows():
        s = row.dropna()
        if len(s) < 2 * n_side:
            continue
        order = s.sort_values(kind="stable")
        w.loc[t, order.index[-n_side:]] = 1.0 / n_side
        if not long_only:
            w.loc[t, order.index[:n_side]] = -1.0 / n_side
    return w


def run(ret: pd.DataFrame, w: pd.DataFrame, cost_bps: float = 0.0) -> pd.DataFrame:
    """Portfolio return per month with weights lagged one month.

    Turnover is the sum of absolute weight changes after drift is ignored (conservative:
    drift is small relative to the monthly rebalance). Cost = turnover * cost_bps / 1e4,
    one-way, charged in the month the trade happens. Returns columns gross, cost, net, turnover.
    """
    wl = w.shift(1).reindex(ret.index).fillna(0.0)
    gross = (wl * ret.fillna(0.0)).sum(axis=1)
    turnover = wl.diff().abs().sum(axis=1)
    turnover.iloc[0] = wl.iloc[0].abs().sum()
    cost = turnover * cost_bps / 1e4
    out = pd.DataFrame({"gross": gross, "cost": cost, "net": gross - cost, "turnover": turnover})
    first = (wl.abs().sum(axis=1) > 0).idxmax()
    return out.loc[first:]
