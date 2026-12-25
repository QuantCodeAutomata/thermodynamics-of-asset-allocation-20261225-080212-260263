# Results

**Paper:** Nayar and Koneru, *Thermodynamics of Asset Allocation*, 2026, arXiv:2612.41262v1.

Verdicts: *reproduced* means within 10% of the paper's value with the same
sign; *not reproduced* means the difference is above 50%, the sign differs or a
qualitative result does not hold; otherwise *partially reproduced*.

## Simulated Three-Bond Portfolio at Zero Temperature: Corner Solution vs. Mean-Standard-Deviation Diversification

Sec. 3.1, Figure 1. `mu = (0.02, 0.03, 0.045)`, `sigma = (0.02, 0.04, 0.03)`,
zero correlation, `B = 1`, long-only and fully invested. Source:
`exp1_weights.csv`, figure `exp1_weights.png`.

| Objective | Weights (bond 1, 2, 3) | Paper | Verdict |
|---|---|---|---|
| Separable (Eq. 3.1) | 0.000, 0.000, 1.000 | 0.000, 0.000, 1.000 | reproduced |
| Portfolio volatility (Eq. 3.6) | 0.161, 0.174, 0.665 | 0.172, 0.162, 0.667 | reproduced |

The free energy at the computed weights (-0.016992) is slightly below the free
energy at the paper's weights (-0.016985): the objective is very flat between
bonds 1 and 2, which explains their exchanged order.

## Simulated Three-Bond Portfolio at Finite Allocation Temperature: Entropy-Driven Diversification

Sec. 3.2, Figure 2. Same bonds, `T_all` in {0.1, 1, 100}. Source:
`exp2_weights.csv`, figure `exp2_temperature_path.png`.

| T_all | Weights (bond 1, 2, 3) | Paper | Verdict |
|---|---|---|---|
| 0.1 | 0.228, 0.187, 0.585 | 0.22, 0.18, 0.58 | reproduced |
| 1 | 0.311, 0.255, 0.434 | 0.313, 0.253, 0.434 | reproduced |
| 100 | 0.333, 0.332, 0.335 | 1/3, 1/3, 1/3 | reproduced |

The allocation entropy rises monotonically with `T_all` (0.869, 0.965, 1.074,
1.099). Adding `T_ret = 1` changes no weight, because the bonds have zero
skewness and excess kurtosis. Verdict for both statements: reproduced.

## Simulated Three-Asset Portfolio with Higher Moments: Return Entropy, Skewness and Kurtosis Penalization at Finite Temperatures

Sec. 3.3, Figures 3-5. Bond-like, stock-like and VC-like assets of Eq. 3.18,
independent, `B = 1`. Sources: `exp3_weights.csv`, `exp3_stationarity.csv`,
figure `exp3_weights.png`.

| (T_all, T_ret) | Asset | Weight | Paper | Verdict |
|---|---|---|---|---|
| (0, 0) | Bond | 0.176 | 0.172 | reproduced |
| (0, 0) | Stocks | 0.774 | 0.778 | reproduced |
| (0, 0) | VC | 0.050 | 0.051 | reproduced |
| (1, 0) | Bond | 0.387 | 0.388 | reproduced |
| (1, 0) | Stocks | 0.478 | 0.480 | reproduced |
| (1, 0) | VC | 0.135 | 0.133 | reproduced |
| (0, 1) | Bond | 0.545 | 0.576 | reproduced |
| (0, 1) | Stocks | 0.417 | 0.424 | reproduced |
| (0, 1) | VC | 0.038 | 0.000 | not reproduced |

The return temperature cuts the VC weight from 0.050 to 0.038 but not to zero.
The cause lies in the functional form: each term of the Eq. 2.12 penalty
contains the VC weight at the third or fourth power before squaring, so its
derivative vanishes at a zero VC weight, while the return term keeps a marginal
free energy of -0.15. At the paper's weights `dF/dw` is -0.0019 (bond),
0.0036 (stocks) and -0.1500 (VC): moving weight into VC lowers `F`, so
(0.576, 0.424, 0) is not a minimum of this free energy.

Reading the penalty with portfolio-level skewness and kurtosis (Eq. 2.8)
instead gives (0.793, 0.187, 0.020) at `T_ret = 1`, further from the paper.

## Equity–Bond Wealth-Management Backtest: Thermodynamic Framework vs. Dynamic Markowitz vs. Markowitz with Heuristic Minimums (SPY/BSV, Jan 2018–Jan 2026)

Sec. 4.2, Figure 7 and Table 3. **The backtest has not been run on market
data:** the TLS certificate of the price-data service had expired, so no bars
could be requested over a verified connection. `python -m exp.exp4` runs the
whole experiment once the service is reachable. The backtest is tested on
synthetic inputs only, and the price-loading code has not been run against the
live service, so its first run may expose defects. The market-data test fails
for the same reason.

| Metric (Markowitz / + heuristics / Thermodynamic) | Paper | Replication | Verdict |
|---|---|---|---|
| Cumulative return | 23.67% / 26.87% / 34.98% | not computed | not reproduced |
| Maximum drawdown | -19.16% / -19.78% / -17.41% | not computed | not reproduced |
| Sharpe ratio | 0.39 / 0.44 / 0.56 | not computed | not reproduced |
| Sortino ratio | 0.48 / 0.54 / 0.56 | not computed | not reproduced |
| Calmar ratio | 0.15 / 0.18 / 0.26 | not computed | not reproduced |
| Average bond/equity weight | 54.9/45.1, 54.6/45.4, 49/51 | not computed | not reproduced |

The temperatures depend only on the FRED series and were computed
(`exp4_temperatures.csv`, weekdays of January 2018 to January 2026). `T_all` is
the positive z-score of the Economic Policy Uncertainty index, `T_ret` that of
the Financial Stress Index.

| Period | Mean T_all | Mean T_ret | Share of days with T_ret > 0 |
|---|---|---|---|
| Full sample | 2.34 | 0.11 | 16% |
| December 2018 | 1.01 | 0.21 | 76% |
| March 2020 | 6.83 | 2.29 | 86% |
| Second half of 2020 | 4.62 | 0.08 | 31% |
| 2022–2023 | 1.24 | 0.06 | 21% |
| April 2025 | 11.17 | 0.16 | 45% |

| Statement of Sec. 4.2 about the conditions | Verdict |
|---|---|
| Financial stress is high in December 2018, March 2020 and 2022–2023 | partially reproduced: mean `T_ret` is above the sample mean in the first two, below it in 2022–2023 |
| Policy uncertainty is high and financial stress low in April 2025 and the second half of 2020 | partially reproduced: mean `T_all` is well above the sample mean in both; mean `T_ret` is below the sample mean in the second half of 2020 but above it in April 2025 (0.16, far below March 2020's 2.29) |

The allocations that the paper reports for these periods were not tested.

## Geographical Allocation Backtest: U.S., Developed ex-U.S., and Emerging Markets (SPY/HEFA/HEEM, Jan 2018–Jan 2026)

Sec. 4.3, Figure 8 and Table 4. **The backtest has not been run on market
data,** for the same reason as the equity–bond backtest. `python -m exp.exp5`
runs it.

| Metric (Markowitz / + heuristics / Thermodynamic) | Paper | Replication | Verdict |
|---|---|---|---|
| Cumulative return | 73.3% / 79.1% / 99.73% | not computed | not reproduced |
| Maximum drawdown | -47.5% / -48.4% / -50.1% | not computed | not reproduced |
| Sharpe ratio | 0.55 / 0.58 / 0.70 | not computed | not reproduced |
| Sortino ratio | 0.64 / 0.68 / 0.82 | not computed | not reproduced |
| Calmar ratio | 0.20 / 0.21 / 0.26 | not computed | not reproduced |
| Average HEFA/SPY/HEEM weight | 35.3/64.7/0.0, 30.4/59.6/10.0, 45.5/42.8/11.7 | not computed | not reproduced |

Temperatures (`exp5_temperatures.csv`):

| Period | Mean T_all | Mean T_ret | Share of days with T_ret > 0 |
|---|---|---|---|
| Full sample | 2.34 | 0.11 | 16% |
| 2022 | 1.17 | 0.10 | 37% |
| 2025 | 7.21 | 0.01 | 4% |

| Statement of Sec. 4.3 about the conditions | Verdict |
|---|---|
| 2022 is a period of financial stress | partially reproduced: stress is positive more often than in the full sample, but its mean is slightly lower |
| 2025 combines high policy uncertainty with low financial stress | reproduced |

## Deviations from the paper

- **Entropy sign.** Eq. 3.9 writes `-T S_all` with `S_all = sum w ln w`, which
  would concentrate the portfolio. The implementation uses `F = U + T sum w ln w`
  (Shannon entropy, the convention under which temperature diversifies, as the
  paper describes).
- **Dimensional temperature.** `T~ = sigma T` (Eq. 3.10) does not say which
  volatility `sigma` is. The mean asset volatility is used; it matches Figure 2.
- **Higher-moment penalty.** The penalty is the squared contraction of the
  weights with the standardised co-cumulant tensors (Eq. 2.12), with excess
  kurtosis and without dividing by the portfolio volatility.
- **Constraints and solver.** Weights are non-negative and sum to one; the
  paper does not state the constraint or the optimiser. SLSQP with several
  starting points is used.
- **Convexity.** For the bond example `sqrt(w' Sigma w)` is a norm, so the
  objective of Eq. 3.6 is convex and has a single minimum.

The following concern the two backtests, which are implemented but not run:

- **Risk term.** The backtests use the variance `w' Sigma w` of annualised
  moments, following Sec. 2.5 ("We choose mean-variance") and the statement of
  Sec. 4.2 that a 60-40 portfolio is obtained at about `B = 2.5`. The
  standard-deviation form of Eq. 3.20 is produced as a sensitivity case.
- **Data source.** The paper uses Polygon.io; the code loads bars from the
  QuantX Dataloader (built on Massive data).
- **Price convention.** Closes are split-adjusted but not dividend-adjusted,
  because the returns of Table 2 (0.27% a year for BSV) are consistent with price
  returns. This has not been checked on data; dividend-adjusted prices are a
  sensitivity case.
- **Rebalancing and timing.** The paper does not specify the rebalancing
  frequency. Weights are chosen daily from data up to the close and earn the
  next day's return. No transaction costs are charged; the paper specifies none.
- **Publication lags.** An EPU observation is used one day after its date and a
  weekly FSI observation six days after. The FRED values are the current
  vintage, not the values as first published.
- **Metric definitions.** Returns are summed without compounding; drawdown is
  taken on that sum; Sharpe and Sortino ratios are annualised with a zero
  risk-free rate; Calmar is the annualised mean return over the maximum
  drawdown. The paper does not give these definitions.

## Not reproduced

- The equity-bond and geographical backtests (Figures 7 and 8, Tables 3 and 4),
  their average weights and their regime-dependent allocations: the TLS
  certificate of the price-data service had expired. They require the service to
  present a valid certificate and the two API keys.
- The per-asset statistics of Table 2, for the same reason.
- A zero VC weight at `T_ret = 1` (Figure 5).
