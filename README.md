# Industry momentum: does it survive costs and factor controls?

![ci](https://github.com/WenleiZheng/industry-factor-backtest/actions/workflows/ci.yml/badge.svg)

A backtest of cross-sectional momentum on the 49 Fama-French US industries (1927 to 2026), built to answer whether the return is something new or the stock momentum factor in another form, and what trading costs leave of it.

![Bar chart of the annual alpha of 12-1 industry momentum: large under CAPM, FF3 and FF5, small and not significant once the momentum factor UMD is added](figures/alpha_by_model.png)

## In 30 seconds

| | |
|---|---|
| **Problem** | Is industry momentum something new, or stock momentum in another form, and what do costs leave of it? |
| **Approach** | Long-short backtest on 49 US industries, 1927 to 2026, with factor regressions and a cost sweep. |
| **Finding** | 12-1 momentum: Sharpe 0.47 before costs, alpha not significant once UMD is controlled for. 1-month momentum keeps its alpha before costs, at three times the turnover. |
| **Limit** | Costs are one flat number, and there is no true hold-out sample. |

## Headline result

- Long the 10 best and short the 10 worst industries by 12-1 momentum: **7.8% a year, Sharpe 0.47** before costs (block-bootstrap 95% interval 0.25 to 0.73), with a **-79% maximum drawdown**.
- For this 12-1 version, controlling for market, size, value and the momentum factor (UMD), alpha is 1.6% a year (t = 1.7), not significant at 5%. The reverse does not hold: UMD keeps a 3.5% alpha (t = 3.4) after controlling for industry momentum.
- That result does not extend to every specification. Without the skipped month (12-0) the alpha is 2.3% (t = 2.4), and **1-month momentum keeps a 5.0% alpha (t = 3.7) before costs**. Its turnover is 3.04 a month against 0.95, so it breaks even at a one-way cost of only 15 bp ([skip-month table](#results)).
- Since 2000, after Moskowitz and Grinblatt (1999) published the effect, the Sharpe ratio is **0.22**.
- At 20 bp one-way cost the full-sample 12-1 Sharpe falls from 0.47 to 0.33.

![Performance](figures/performance.png)

## How it works

- **Data.** [Kenneth French's data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), through October 2026: 49 value-weighted industry portfolios, Fama-French 3 and 5 factors (each model takes all its factors from its own file, since the two SMB series differ), UMD. Downloaded by script, not committed.
- **Signal.** Cumulative return over months t-12 to t-2 for a position held in month t. A test checks that changing later returns does not change the signal.
- **Portfolio.** Equal weight, 10 long and 10 short, rebalanced monthly. 12-1 follows the convention for stock momentum and UMD. It is not the only natural choice for industries: Moskowitz and Grinblatt (1999) find industry momentum strong at the 1-month horizon, so the skip variants are reported too.
- **Costs.** One-way cost times turnover, where turnover is measured against last month's weights after they drift with returns.
- **Statistics.** OLS with Newey-West errors (6 lags), circular block bootstrap (12-month blocks, 2,000 draws), written in NumPy.

## Results

Sample 1927-07 to 2026-10, 1,192 months. All numbers are in [results/results.json](results/results.json).

| Strategy | Mean (ann.) | Volatility | Sharpe | Max drawdown |
|---|---|---|---|---|
| **Industry momentum, long-short** | 7.8% | 16.4% | 0.47 | -79% |
| Long-only top 10 | 13.4% | 20.7% | 0.65 | -77% |
| Equal-weight 49 industries | 9.3% | 20.4% | 0.46 | -85% |
| US market | 8.2% | 18.4% | 0.45 | -84% |
| Fama-French UMD | 7.3% | 16.3% | 0.44 | -78% |

Mean and Sharpe of the three long-only rows are in excess of the T-bill rate; their drawdowns are on total returns. The fair baseline for the long-only portfolio is the equal-weight row.

**Costs.** Average monthly turnover is 0.95 (trades worth 95% of capital, against 200% gross exposure). Break-even one-way cost on the mean return is 68 bp.

| One-way cost | 0 | 5 bp | 10 bp | 20 bp | 50 bp |
|---|---|---|---|---|---|
| Mean (ann.) | 7.8% | 7.2% | 6.6% | 5.5% | 2.1% |
| Sharpe | 0.47 | 0.44 | 0.40 | 0.33 | 0.12 |

**Attribution** of the long-short return:

| Model | Alpha (ann.) | t(alpha) | Momentum loading | R² |
|---|---|---|---|---|
| CAPM | 9.4% | 6.3 | | 0.05 |
| FF3 | 10.6% | 6.9 | | 0.15 |
| FF3 + UMD | 1.6% | 1.7 | 0.81 (t = 26) | 0.64 |
| FF5 (1963 on) | 9.9% | 4.7 | | 0.06 |
| FF5 + UMD (1963 on) | 1.8% | 1.5 | 0.90 (t = 32) | 0.70 |

**Skip month.** Same 10/10 portfolio; alpha is against FF3 + UMD, full sample, before costs.

| Signal (lookback-skip) | Mean (ann.) | Sharpe | Monthly turnover | Break-even cost | Alpha (ann.) | t(alpha) |
|---|---|---|---|---|---|---|
| **12-1 (headline)** | 7.8% | 0.47 | 0.95 | 68 bp | 1.6% | 1.7 |
| 12-0 | 8.3% | 0.50 | 0.92 | 75 bp | 2.3% | 2.4 |
| 6-1 | 4.1% | 0.25 | 1.40 | 24 bp | -0.4% | -0.3 |
| 6-0 | 5.3% | 0.33 | 1.28 | 35 bp | 1.0% | 0.7 |
| 1-0 (1-month) | 5.3% | 0.40 | 3.04 | 15 bp | 5.0% | 3.7 |

Whether UMD "explains" industry momentum therefore depends on the signal. UMD is itself built on a 12-1 window, so it is the closest match for the 12-1 version.

**Stability.** Sharpe by period: 0.25 (1927-1949), 0.99 (1950-1974), 0.76 (1975-1999), 0.04 (2000-2012), 0.48 (2013-2026).

**Parameter grid**, long-short Sharpe with one month skipped, all nine cells:

| Lookback (months) / names per side | 5 | 10 | 15 |
|---|---|---|---|
| 6 | 0.23 | 0.25 | 0.24 |
| 9 | 0.32 | 0.36 | 0.39 |
| 12 | 0.48 | 0.47 | 0.52 |

Within this grid, longer lookbacks do better. Nothing beyond 12 months was tested. Equal-weighted industry returns give a Sharpe of 0.70, but they lean toward small stocks, which cost more to trade.

## Run it

Python 3.10 or newer.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check . && pytest          # synthetic data, includes an end-to-end run of the study
python scripts/download_data.py
python scripts/run_analysis.py  # writes results/results.json and figures/performance.png
```

Code: `src/indmom/` (`data.py` parsing, `backtest.py` signal, weights and costs, `stats.py` statistics), `scripts/run_analysis.py` (the study), `tests/`.

## Design decisions

- **One specification, stated up front**, plus a full grid. No cell is picked after the fact.
- **Turnover with drift.** Comparing target weights month to month would report 0.84 instead of 0.95 and overstate the break-even cost (77 bp instead of 68 bp).
- **Spanning tests in both directions**, because a high loading alone does not say which factor contains the other.

## Limitations

- Costs are one flat number. No short-selling fees, market impact or change in costs across decades.
- Industry portfolios are indexes, not instruments you can trade directly, and French revises the history between releases.
- Nothing is a true hold-out: the specification comes from the literature, but I looked at the full history. The post-2000 period is the closest thing to out-of-sample.
- Part of the overlap with UMD is mechanical: both rank on the same past window and use the same underlying stocks.
- The Sharpe interval does not account for the nine-cell grid or the skip variants. No taxes or capital constraints.

## References

- Jegadeesh and Titman (1993), Returns to buying winners and selling losers, *Journal of Finance*.
- Moskowitz and Grinblatt (1999), Do industries explain momentum?, *Journal of Finance*.
- Daniel and Moskowitz (2016), Momentum crashes, *Journal of Financial Economics*.
- Newey and West (1987), A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix, *Econometrica*.
