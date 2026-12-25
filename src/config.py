"""Experiment parameters. Section and equation numbers refer to the paper."""

# --- Common ------------------------------------------------------------------
# Edgeworth coefficient of squared skewness in the return entropy (dimensionless; Eq. 2.12).
EDGEWORTH_C3 = 0.8
# Edgeworth coefficient of squared excess kurtosis (dimensionless; Eq. 2.12).
EDGEWORTH_C4 = 1.06
# SLSQP convergence tolerance on the objective (dimensionless; not specified in the paper).
SLSQP_FTOL = 1e-12
# SLSQP iteration cap per start (count; not specified in the paper).
SLSQP_MAXITER = 500
# Seed of the random Dirichlet starting points (integer; not specified in the paper).
RANDOM_SEED = 42

# --- Exp 1: three bonds at zero temperature (Sec. 3.1) -------------------------
# Excess returns of the three bonds (annual decimal; Sec. 3.1).
BOND_MU = (0.02, 0.03, 0.045)
# Volatilities of the three bonds (annual decimal; Sec. 3.1).
BOND_SIGMA = (0.02, 0.04, 0.03)
# Dimensionless risk aversion B of the simulations (Sec. 3.4).
SIM_B = 1.0
# Random starting points of the multi-start optimizer (count; not specified in the paper).
BOND_N_STARTS = 20
# Weights reported for the mean-standard deviation objective (Sec. 3.1, Figure 1).
PAPER_EXP1_WEIGHTS = (0.172, 0.162, 0.667)

# --- Exp 2: three bonds at finite allocation temperature (Sec. 3.2) ------------
# Dimensionless allocation temperatures (Sec. 3.2).
BOND_T_ALL_GRID = (0.1, 1.0, 100.0)
# Return temperature used to check the effect of the return entropy (dimensionless, Eq. 3.15).
BOND_T_RET_CHECK = 1.0
# Weights reported per allocation temperature (Sec. 3.2 and Figure 2).
PAPER_EXP2_WEIGHTS = {
    0.1: (0.22, 0.18, 0.58),
    1.0: (0.313, 0.253, 0.434),
    100.0: (1 / 3, 1 / 3, 1 / 3),
}

# --- Exp 3: three assets with higher moments (Sec. 3.3) ------------------------
# Excess returns of the bond-like, stock-like and VC-like assets (annual decimal; Eq. 3.18).
ASSET_MU = (0.03, 0.12, 0.15)
# Volatilities (annual decimal; Eq. 3.18).
ASSET_SIGMA = (0.05, 0.10, 0.45)
# Standardised third moments, i.e. skewness (dimensionless; Eq. 3.18).
ASSET_NU3 = (0.0, -0.5, 1.0)
# Standardised fourth moments, i.e. kurtosis, 3 = Gaussian (dimensionless; Eq. 3.18).
ASSET_NU4 = (3.0, 6.0, 10.0)
# (T_all, T_ret) settings (dimensionless; Sec. 3.3, Figures 3-5).
ASSET_TEMPERATURES = ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))
# Random starting points of the multi-start optimizer (count; not specified in the paper).
ASSET_N_STARTS = 30
# Weights reported per (T_all, T_ret), in asset order bond, stock, VC (Figures 3-5).
PAPER_EXP3_WEIGHTS = {
    (0.0, 0.0): (0.172, 0.778, 0.051),
    (1.0, 0.0): (0.388, 0.480, 0.133),
    (0.0, 1.0): (0.576, 0.424, 0.0),
}

# --- Exp 4 and 5: wealth-management backtests (Sec. 4) -------------------------
# First and last calendar date of the daily data (ISO date; Sec. 4.1, January 2018 to January 2026).
BACKTEST_START = "2018-01-01"
BACKTEST_END = "2026-01-31"
# Equity-bond tickers (Sec. 4.1).
EQUITY_BOND_TICKERS = ("BSV", "SPY")
# Geographical tickers (Sec. 4.1).
GEOGRAPHY_TICKERS = ("HEFA", "SPY", "HEEM")
# Whether bars are dividend-adjusted (boolean; the returns of the paper's Table 2 are consistent with price returns).
ADJUST_DIVIDENDS = False
# Dimensionless risk aversion B of the backtests (Sec. 4.1).
BACKTEST_B = 2.5
# Risk term of the backtest free energy: "variance" (Sec. 2.5) or "std" (Eq. 3.20).
BACKTEST_RISK_FORM = "variance"
# Risk term of the backtest sensitivity table (Eq. 3.20).
SENSITIVITY_RISK_FORM = "std"
# Observations before the first allocation of the expanding window (trading days; Sec. 4.1).
MIN_WINDOW = 60
# Annualisation factor of daily means and covariances (trading days per year).
PERIODS_PER_YEAR = 252
# Minimum weight per bucket of the heuristic portfolio (decimal; Sec. 4).
HEURISTIC_MIN_WEIGHT = 0.10
# Random starting points per daily optimisation, besides vertices, centre and previous
# weights (count; not specified in the paper).
BACKTEST_N_STARTS = 6
# First date of the macro series, early enough to have a published value on the first
# trading day (ISO date; not specified in the paper).
FRED_START = "2017-11-01"
# FRED series of the allocation temperature: daily US Economic Policy Uncertainty (ref. [3]).
EPU_SERIES = "USEPUINDXD"
# FRED series of the return temperature: St. Louis Fed Financial Stress Index (ref. [4]).
FSI_SERIES = "STLFSI4"
# Theoretical mean and standard deviation of EPU (index points; Sec. 4.1).
EPU_MEAN = 100.0
EPU_STD = 40.0
# Theoretical mean and standard deviation of FSI (index units; Sec. 4.1).
FSI_MEAN = 0.0
FSI_STD = 1.0
# Publication delay of a daily EPU observation (calendar days; not specified in the paper).
EPU_LAG_DAYS = 1
# Publication delay of a weekly (Friday-dated) FSI observation, released the following
# Thursday (calendar days; not specified in the paper).
FSI_LAG_DAYS = 6

# Table 3: average weights in ticker order (BSV, SPY).
PAPER_EXP4_AVG_WEIGHTS = {
    "Markowitz": (0.549, 0.451),
    "Markowitz + heuristics": (0.546, 0.454),
    "Thermodynamic": (0.49, 0.51),
}
# Table 4: average weights in ticker order (HEFA, SPY, HEEM).
PAPER_EXP5_AVG_WEIGHTS = {
    "Markowitz": (0.353, 0.647, 0.0),
    "Markowitz + heuristics": (0.304, 0.596, 0.10),
    "Thermodynamic": (0.455, 0.428, 0.117),
}
# Figure 7: equity-bond performance.
PAPER_EXP4_METRICS = {
    "Markowitz": {"cumulative_return": 0.2367, "max_drawdown": -0.1916, "sharpe": 0.39,
                  "sortino": 0.48, "calmar": 0.15},
    "Markowitz + heuristics": {"cumulative_return": 0.2687, "max_drawdown": -0.1978,
                               "sharpe": 0.44, "sortino": 0.54, "calmar": 0.18},
    "Thermodynamic": {"cumulative_return": 0.3498, "max_drawdown": -0.1741, "sharpe": 0.56,
                      "sortino": 0.56, "calmar": 0.26},
}
# Figure 8: geographical performance.
PAPER_EXP5_METRICS = {
    "Markowitz": {"cumulative_return": 0.733, "max_drawdown": -0.475, "sharpe": 0.55,
                  "sortino": 0.64, "calmar": 0.20},
    "Markowitz + heuristics": {"cumulative_return": 0.791, "max_drawdown": -0.484,
                               "sharpe": 0.58, "sortino": 0.68, "calmar": 0.21},
    "Thermodynamic": {"cumulative_return": 0.9973, "max_drawdown": -0.501, "sharpe": 0.70,
                      "sortino": 0.82, "calmar": 0.26},
}
# Table 2: per-asset annualised return, volatility, Sharpe ratio and maximum drawdown.
PAPER_TABLE2 = {
    "BSV": {"annualised_return": 0.0027, "volatility": 0.0262, "sharpe": 0.11,
            "max_drawdown": -0.1108},
    "SPY": {"annualised_return": 0.1257, "volatility": 0.1951, "sharpe": 0.70,
            "max_drawdown": -0.3410},
    "HEFA": {"annualised_return": 0.1044, "volatility": 0.1658, "sharpe": 0.68,
             "max_drawdown": -0.3239},
    "HEEM": {"annualised_return": 0.0628, "volatility": 0.1855, "sharpe": 0.42,
             "max_drawdown": -0.3353},
}

# Periods discussed for the equity-bond portfolio (ISO date ranges; Sec. 4.2).
EXP4_PERIODS = {
    "December 2018": ("2018-12-01", "2018-12-31"),
    "March 2020": ("2020-03-01", "2020-03-31"),
    "second half of 2020": ("2020-07-01", "2020-12-31"),
    "2022-2023": ("2022-01-01", "2023-12-31"),
    "April 2025": ("2025-04-01", "2025-04-30"),
}
# Periods discussed for the geographical portfolio (ISO date ranges; Sec. 4.3).
EXP5_PERIODS = {
    "2022": ("2022-01-01", "2022-12-31"),
    "2025": ("2025-01-01", "2025-12-31"),
}
