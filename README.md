# Industry momentum: does it survive costs and factor controls?

![ci](https://github.com/WenleiZheng/industry-factor-backtest/actions/workflows/ci.yml/badge.svg)

Backtest of cross-sectional momentum across the 49 Fama-French US industries, 1927 to 2026: performance, transaction costs, subperiods, a parameter grid, and attribution to the Fama-French factors.

## Question

Industries that did well over the past year tend to keep doing well for a few months. Is that a real, tradable edge, or is it the well-known stock momentum factor in disguise, and does it survive trading costs?

## Data

[Kenneth French's data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), through October 2026 (CRSP-based): 49 industry portfolios (value-weighted monthly returns), Fama-French 3 and 5 factors, and the momentum factor (UMD). Not stored in the repo: `python scripts/download_data.py`. Missing codes (-99.99) become NaN and an industry with an incomplete window is simply not ranked that month.

## Method

- **Signal.** Cumulative return over months t-12 to t-2 (skipping the most recent month), as in Fama-French's momentum factor. Known at the end of month t-1, so there is no look-ahead (checked in the tests).
- **Portfolio.** Each month, long the 10 industries with the highest signal and short the 10 with the lowest, equal weight, rebalanced monthly, held for one month.
- **Fixed in advance:** 12-1 lookback, 10 per side. Everything else is a robustness check, and every grid cell is reported.
- **Costs.** One-way cost in basis points times turnover (sum of absolute weight changes).
- **Attribution.** OLS of the long-short return on market, size, value (FF3), then profitability and investment (FF5), then with UMD added. Newey-West standard errors, 6 lags. FF5 data start in 1963-07.
- **Uncertainty.** Circular block bootstrap (12-month blocks, 2,000 draws) for the Sharpe ratio.

## Results (sample 1927-07 to 2026-10, 1,192 months)

### 1. A positive but modest return, with very deep drawdowns

| Strategy | Mean (ann.) | Volatility | Sharpe | Max drawdown |
|---|---|---|---|---|
| **Industry momentum, long-short 10/10** | 7.8% | 16.4% | 0.47 (95% CI 0.25 to 0.73) | -79% |
| Long-only top 10 (excess of T-bill) | 13.4% | 20.7% | 0.65 | -77% |
| Equal-weight 49 industries (excess of T-bill) | 9.3% | 20.4% | 0.46 | -85% |
| US market (excess of T-bill) | 8.2% | 18.4% | 0.45 | -84% |
| Fama-French UMD (stock momentum) | 7.3% | 16.3% | 0.44 | -78% |

The long-short portfolio is zero-investment, so its Sharpe uses the raw return; the long-only rows are excess of the T-bill rate. The long-short Sharpe has a wide interval, from 0.25 to 0.73.

![Performance](figures/performance.png)

### 2. Trading costs eat a lot of it

Monthly turnover is 0.84 (84% of the portfolio's gross exposure of 2 is traded each month).

| One-way cost | 0 | 5 bp | 10 bp | 20 bp | 50 bp |
|---|---|---|---|---|---|
| Mean (ann.) | 7.8% | 7.3% | 6.8% | 5.8% | 2.7% |
| Sharpe | 0.47 | 0.44 | 0.41 | 0.35 | 0.17 |

Break-even cost is about 77 bp one way. That is far above what liquid industry ETFs cost today, but historical costs, short-selling fees and market impact were much higher, so the early decades are the less realistic ones.

### 3. It is the momentum factor, not new alpha

| Model | Alpha (ann.) | t(alpha) | Momentum loading | R² |
|---|---|---|---|---|
| CAPM | 9.4% | 6.3 | | 0.05 |
| FF3 | 10.6% | 6.9 | | 0.15 |
| FF3 + UMD | 1.6% | 1.7 | 0.81 (t = 26) | 0.64 |
| FF5 (1963 on) | 9.9% | 4.7 | | 0.06 |
| FF5 + UMD (1963 on) | 1.9% | 1.5 | 0.90 (t = 32) | 0.70 |

Against the market and the classic value/size factors, the strategy looks like a large, highly significant alpha. Once UMD is added, the alpha drops to about 2% and loses significance, and the UMD loading is 0.8 to 0.9. Industry momentum is largely the same exposure as stock momentum, which is already well known.

### 4. The return is not stable over time

| Period | Mean (ann.) | Sharpe | Max drawdown |
|---|---|---|---|
| 1927-1949 | 5.3% | 0.25 | -79% |
| 1950-1974 | 12.0% | 0.99 | -26% |
| 1975-1999 | 9.9% | 0.76 | -31% |
| 2000-2012 | 0.8% | 0.04 | -54% |
| 2013-2026 | 7.0% | 0.48 | -26% |

The edge was close to zero from 2000 to 2012, which includes the 2009 momentum crash.

### 5. Parameter grid (all cells shown)

Annualised Sharpe of the long-short portfolio, by lookback (months, skipping the last one) and names per side:

| Lookback \ names per side | 5 | 10 | 15 |
|---|---|---|---|
| 6 | 0.23 | 0.25 | 0.24 |
| 9 | 0.32 | 0.36 | 0.39 |
| 12 | 0.48 | 0.47 | 0.52 |

Longer lookbacks work better. The 12-month setting was chosen before looking at results, and it is also the best row here; that agreement is partly the grid's design (I did not test lookbacks beyond 12), so treat the row ordering as descriptive. Using equal-weighted industry returns instead of value-weighted gives a Sharpe of 0.70, but equal-weighted industries lean toward small stocks, which are costlier to trade.

## What the results show

- Industry momentum earned about 8% a year with a Sharpe of about 0.5 over a century, about the same as the stock momentum factor and the market itself.
- Most of it is explained by the momentum factor. After controlling for UMD there is no statistically significant leftover alpha.
- It is expensive to run: 84% monthly turnover. A 20 bp cost takes the Sharpe from 0.47 to 0.35.
- It is not reliable: near zero for 13 years, with drawdowns of 50 to 80% in the long-short portfolio.

## Limitations

- **No trading frictions beyond a flat cost.** No short-selling fees, no market impact, no cost difference between eras.
- **Value-weighted industry indexes are not tradable portfolios as such.** They stand in for industry ETFs or baskets.
- **Overlap with UMD is partly mechanical.** Both use 12-2 past returns, and industries are made of the same stocks.
- **Full-sample statistics.** Nothing here is out-of-sample; the signal is standard in the literature, but I looked at the full history.
- **The Sharpe interval ignores parameter choice.** The grid has 9 cells and the interval is for the one fixed in advance.
- **No taxes, no capital constraints.** Max drawdowns of this size would not be survivable with leverage.

## Reproduce

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # 9 tests, synthetic data, incl. an end-to-end run of the script
python scripts/download_data.py
PYTHONPATH=. python scripts/run_analysis.py   # a few seconds
```

Outputs: `results/results.json`, `figures/performance.png`.

## Layout

```
src/indmom/data.py       parse Ken French files
src/indmom/backtest.py   signal, weights, returns, costs
src/indmom/stats.py      performance, Newey-West OLS, block bootstrap
scripts/run_analysis.py  the whole study
tests/test_core.py       look-ahead, weights, costs, regression recovery
```

## References

- Jegadeesh, N., Titman, S. (1993). Returns to buying winners and selling losers. *Journal of Finance*.
- Moskowitz, T., Grinblatt, M. (1999). Do industries explain momentum? *Journal of Finance*.
- Fama, E., French, K. (2015). A five-factor asset pricing model. *Journal of Financial Economics*.
- Daniel, K., Moskowitz, T. (2016). Momentum crashes. *Journal of Financial Economics*.
- Newey, W., West, K. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*.
