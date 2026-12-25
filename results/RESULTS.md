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

## Not reproduced

- The equity-bond and geographical backtests (Figures 7 and 8, Tables 3 and 4)
  have no results yet: the market-data service could not be reached.
- A zero VC weight at `T_ret = 1` (Figure 5).
