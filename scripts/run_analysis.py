"""Run the whole study. Headline spec is fixed in advance: 12-1 momentum, 10 long / 10 short,
equal weight, value-weighted industry returns, monthly. Everything else is a robustness check."""
import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from indmom import backtest as bt
from indmom import data, stats

ROOT = Path(os.environ.get("INDMOM_OUT", Path(__file__).resolve().parents[1]))
ind, fac, fac5 = data.industries("value"), data.factors(), data.factors5()
rf = fac["RF"]
res: dict = {}

# --- headline strategy ---------------------------------------------------------------
sig = bt.momentum_signal(ind, 12, 1)
w_ls = bt.weights(sig, 10)
w_lo = bt.weights(sig, 10, long_only=True)
ls = bt.run(ind, w_ls)
lo = bt.run(ind, w_lo)
ew = ind.mean(axis=1, skipna=True).loc[ls.index]  # equal-weight all industries (benchmark)
mkt = (fac["Mkt-RF"] + fac["RF"]).loc[ls.index]
res["sample"] = [str(ls.index[0]), str(ls.index[-1])]

rows = {
    "Long-short (10/10)": stats.perf(ls.gross),
    "Long-only top 10": stats.perf(lo.gross.loc[ls.index], rf),
    "Equal-weight 49 industries": stats.perf(ew, rf),
    "US market (Mkt)": stats.perf(mkt, rf),
    "FF momentum factor (UMD)": stats.perf(fac["Mom"].loc[ls.index].dropna()),
}
res["performance"] = rows
res["sharpe_ci_ls"] = stats.block_bootstrap_sharpe(ls.gross).tolist()
res["turnover_ls_monthly"] = float(ls.turnover.mean())

# --- costs ---------------------------------------------------------------------------
res["costs"] = {}
for bps in (0, 5, 10, 20, 50):
    r = bt.run(ind, w_ls, bps)
    p = stats.perf(r.net)
    res["costs"][str(bps)] = {"mean_ann": p["mean_ann"], "sharpe": p["sharpe"]}
be = res["performance"]["Long-short (10/10)"]["mean_ann"] / (12 * res["turnover_ls_monthly"]) * 1e4
res["breakeven_cost_bps"] = float(be)

# --- factor attribution --------------------------------------------------------------
y = ls.gross
res["attribution"] = {}
specs = {
    "CAPM": (["Mkt-RF"], fac),
    "FF3": (["Mkt-RF", "SMB", "HML"], fac),
    "FF3+Mom": (["Mkt-RF", "SMB", "HML", "Mom"], fac),
    "FF5": (["Mkt-RF", "SMB", "HML", "RMW", "CMA"], fac5),  # five-factor file starts 1963-07
    "FF5+Mom": (["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"], fac5),
}
for name, (cols, source) in specs.items():
    r = stats.ols_nw(y, source[cols])  # months missing from the factor file are dropped
    res["attribution"][name] = {
        "n": r.attrs["n"], "r2": r.attrs["r2"],
        "alpha_ann": r.coef["alpha"] * 12, "alpha_t": r.t["alpha"],
        "loadings": {c: {"beta": r.coef[c], "t": r.t[c]} for c in cols},
    }

# --- spanning test in the other direction: does industry momentum explain UMD? --------
r = stats.ols_nw(fac["Mom"].loc[y.index], fac[["Mkt-RF", "SMB", "HML"]].loc[y.index].assign(IndMom=y))
res["umd_on_industry_momentum"] = {"alpha_ann": r.coef["alpha"] * 12, "alpha_t": r.t["alpha"],
                                   "beta": r.coef["IndMom"], "r2": r.attrs["r2"]}

# --- skip month: the same test with and without it, including 1-month momentum --------
res["skip_variants"] = []
for lb, skip in [(12, 1), (12, 0), (6, 1), (6, 0), (1, 0)]:
    r = bt.run(ind, bt.weights(bt.momentum_signal(ind, lb, skip), 10))
    p = stats.perf(r.gross)
    a = stats.ols_nw(r.gross, fac[["Mkt-RF", "SMB", "HML", "Mom"]])
    turnover = float(r.turnover.mean())
    res["skip_variants"].append({
        "lookback": lb, "skip": skip, "mean_ann": p["mean_ann"], "sharpe": p["sharpe"],
        "turnover_monthly": turnover, "breakeven_cost_bps": p["mean_ann"] / (12 * turnover) * 1e4,
        "alpha_ann": a.coef["alpha"] * 12, "alpha_t": a.t["alpha"],
    })

# --- after Moskowitz-Grinblatt (1999) was published ------------------------------------
res["post_publication"] = stats.perf(ls.gross.loc["2000":])

# --- subperiods ----------------------------------------------------------------------
res["subperiods"] = {}
for a, b in [("1927", "1949"), ("1950", "1974"), ("1975", "1999"), ("2000", "2012"), ("2013", "2026")]:
    s = ls.gross.loc[a:b]
    res["subperiods"][f"{a}-{b}"] = stats.perf(s)

# --- robustness grid: every cell reported, no selection --------------------------------
grid = []
for lb in (6, 9, 12):
    for n in (5, 10, 15):
        r = bt.run(ind, bt.weights(bt.momentum_signal(ind, lb, 1), n)).gross
        p = stats.perf(r)
        grid.append({"lookback": lb, "n_side": n, "mean_ann": p["mean_ann"], "sharpe": p["sharpe"]})
res["grid"] = grid
ewi = data.industries("equal")
r = bt.run(ewi, bt.weights(bt.momentum_signal(ewi, 12, 1), 10)).gross
res["equal_weighted_industries_ls"] = stats.perf(r)

# --- figures -------------------------------------------------------------------------
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for name, r in [("Long-short", ls.gross), ("Equal-weight 49", ew - rf.loc[ew.index]), ("Market", mkt - rf.loc[mkt.index])]:
    ax[0].plot(r.index.to_timestamp(), np.log((1 + r).cumprod()), label=name)
ax[0].set_title("Cumulative log return (excess of T-bill for long-only)")
ax[0].legend(); ax[0].grid(alpha=.3)
roll = ls.gross.rolling(60).mean() * 12
ax[1].plot(roll.index.to_timestamp(), roll)
ax[1].axhline(0, color="k", lw=.8)
ax[1].set_title("Long-short, rolling 5-year annualised mean")
ax[1].grid(alpha=.3)
fig.tight_layout(); (ROOT / "figures").mkdir(parents=True, exist_ok=True)
fig.savefig(ROOT / "figures/performance.png", dpi=130)

(ROOT / "results").mkdir(parents=True, exist_ok=True)
(ROOT / "results/results.json").write_text(json.dumps(res, indent=2, default=float))
print(json.dumps(res, indent=1, default=float))
