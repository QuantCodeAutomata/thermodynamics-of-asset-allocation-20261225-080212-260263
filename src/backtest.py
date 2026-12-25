"""Expanding-window daily backtest of the three allocation frameworks (Sec. 4).

The weights decided at the close of day t use returns up to and including t
and temperatures published by t; they earn the returns of day t + 1.
"""

import numpy as np
import pandas as pd

from src import config
from src.moments import sample_moments
from src.optimizer import solve_allocation

MARKOWITZ = "Markowitz"
HEURISTIC = "Markowitz + heuristics"
THERMODYNAMIC = "Thermodynamic"
STRATEGIES = (MARKOWITZ, HEURISTIC, THERMODYNAMIC)


def daily_returns(close: pd.DataFrame) -> pd.DataFrame:
    """Simple daily returns of a (date x ticker) close table, on common dates only."""
    if close.isna().any().any():
        raise ValueError(f"missing closes: {close.isna().sum().to_dict()}")
    return close.pct_change().iloc[1:]


def run_backtest(
    returns: pd.DataFrame,
    temperatures: pd.DataFrame,
    b: float = config.BACKTEST_B,
    risk_form: str = config.BACKTEST_RISK_FORM,
    min_window: int = config.MIN_WINDOW,
    min_weight: float = config.HEURISTIC_MIN_WEIGHT,
    n_starts: int = config.BACKTEST_N_STARTS,
    strategies: tuple[str, ...] = STRATEGIES,
    normalise_shape: bool = False,
) -> dict[str, pd.DataFrame]:
    """Daily weights of each strategy, indexed by decision date.

    Args:
        returns: Daily simple returns (date x ticker).
        temperatures: Columns ``t_all`` and ``t_ret`` on the same dates.
        b: Risk aversion B.
        risk_form: "std" or "variance".
        min_window: Return observations before the first decision.
        min_weight: Per-asset floor of the heuristic strategy.
        n_starts: Random starts per optimisation.
        strategies: Subset of ``STRATEGIES``.
        normalise_shape: Passed to the return entropy.

    Returns:
        ``{strategy: DataFrame(date x ticker)}``.
    """
    unknown = set(strategies) - set(STRATEGIES)
    if unknown:
        raise ValueError(f"unknown strategies: {sorted(unknown)}")
    if len(returns) <= min_window:
        raise ValueError(f"need more than {min_window} returns, got {len(returns)}")
    if not temperatures.index.equals(returns.index):
        raise ValueError("temperatures must share the index of returns")

    values = returns.to_numpy()
    decisions = returns.index[min_window - 1:]
    weights = {name: np.empty((len(decisions), values.shape[1])) for name in strategies}
    previous: dict[str, np.ndarray] = {}
    for row, date in enumerate(decisions):
        moments = sample_moments(values[: min_window + row], config.PERIODS_PER_YEAR)
        for name in strategies:
            thermo = name == THERMODYNAMIC
            solution = solve_allocation(
                moments,
                b=b,
                t_all=float(temperatures.at[date, "t_all"]) if thermo else 0.0,
                t_ret=float(temperatures.at[date, "t_ret"]) if thermo else 0.0,
                risk_form=risk_form,
                min_weight=min_weight if name == HEURISTIC else 0.0,
                n_starts=n_starts,
                seed=config.RANDOM_SEED,
                extra_starts=[previous[name]] if name in previous else [],
                normalise_shape=normalise_shape,
            )
            weights[name][row] = previous[name] = solution
    return {
        name: pd.DataFrame(table, index=decisions, columns=returns.columns)
        for name, table in weights.items()
    }


def strategy_returns(weights: pd.DataFrame, returns: pd.DataFrame) -> pd.Series:
    """Daily portfolio return: weights of the previous close times today's returns."""
    held = weights.reindex(returns.index).shift(1)
    start = returns.index.get_loc(weights.index[0]) + 1
    held, realised = held.iloc[start:], returns[weights.columns].iloc[start:]
    if held.isna().any().any():
        raise ValueError("weights have gaps inside the holding period")
    return (held * realised).sum(axis=1)
