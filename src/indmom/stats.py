"""Performance statistics and OLS with Newey-West errors (numpy only)."""
import numpy as np
import pandas as pd


def perf(r: pd.Series, rf: pd.Series | None = None) -> dict:
    """Annualised mean, volatility, Sharpe (excess of rf when given), max drawdown, hit rate."""
    x = r - rf.reindex(r.index) if rf is not None else r
    mu, sd = x.mean() * 12, x.std(ddof=1) * np.sqrt(12)
    wealth = (1 + r).cumprod()
    dd = (wealth / wealth.cummax().clip(lower=1.0) - 1).min()  # peak includes the starting 1
    return {"n_months": int(len(r)), "mean_ann": mu, "vol_ann": sd, "sharpe": mu / sd,
            "max_drawdown": dd, "hit_rate": float((r > 0).mean())}


def ols_nw(y: pd.Series, X: pd.DataFrame, lags: int = 6) -> pd.DataFrame:
    """OLS with an intercept and Newey-West (Bartlett) covariance. Returns coef, se, t."""
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    Y = d["y"].to_numpy()
    Z = np.column_stack([np.ones(len(d)), d.drop(columns="y").to_numpy()])
    beta = np.linalg.solve(Z.T @ Z, Z.T @ Y)
    u = Y - Z @ beta
    S = (Z * u[:, None]).T @ (Z * u[:, None])
    for lag in range(1, lags + 1):
        G = (Z[lag:] * u[lag:, None]).T @ (Z[:-lag] * u[:-lag, None])
        S += (1 - lag / (lags + 1)) * (G + G.T)
    A = np.linalg.inv(Z.T @ Z)
    se = np.sqrt(np.diag(A @ S @ A))
    names = ["alpha"] + list(X.columns)
    out = pd.DataFrame({"coef": beta, "se": se, "t": beta / se}, index=names)
    out.attrs["r2"] = 1 - (u @ u) / ((Y - Y.mean()) @ (Y - Y.mean()))
    out.attrs["n"] = len(d)
    return out


def block_bootstrap_sharpe(r: pd.Series, n_boot: int = 2000, block: int = 12, seed: int = 42):
    """Circular block bootstrap 95% interval for the annualised Sharpe ratio."""
    rng = np.random.default_rng(seed)
    x = r.to_numpy()
    n = len(x)
    k = int(np.ceil(n / block))
    out = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n, k)
        idx = ((starts[:, None] + np.arange(block)) % n).ravel()[:n]
        s = x[idx]
        out[b] = s.mean() / s.std(ddof=1) * np.sqrt(12)
    return np.percentile(out, [2.5, 97.5])
