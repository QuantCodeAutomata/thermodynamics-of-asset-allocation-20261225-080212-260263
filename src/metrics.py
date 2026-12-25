"""Performance statistics of daily return series.

Strategy results follow the paper's aggregate PnL without compounding or
leverage (Sec. 4.1): the equity curve is the running sum of daily returns.
"""

import numpy as np
import pandas as pd
import quantstats as qs


def additive_drawdown(returns: pd.Series) -> pd.Series:
    """Drawdown of the uncompounded equity curve, which starts at zero."""
    curve = returns.cumsum()
    return curve - np.maximum(curve.cummax(), 0.0)


def performance_summary(returns: pd.Series, periods_per_year: int) -> dict[str, float]:
    """Uncompounded cumulative return, drawdown and risk-adjusted ratios.

    Sharpe and Sortino ratios are annualised with a zero risk-free rate; the
    Calmar ratio divides the annualised mean return by the maximum drawdown.
    """
    if len(returns) < 2 or not np.isfinite(returns.to_numpy()).all():
        raise ValueError("returns must hold at least two finite observations")
    drawdown = float(additive_drawdown(returns).min())
    annual_return = float(returns.mean() * periods_per_year)
    return {
        "cumulative_return": float(returns.sum()),
        "max_drawdown": drawdown,
        "sharpe": float(qs.stats.sharpe(returns, periods=periods_per_year)),
        "sortino": float(qs.stats.sortino(returns, periods=periods_per_year)),
        "calmar": annual_return / abs(drawdown) if drawdown < 0 else float("nan"),
    }


def asset_summary(returns: pd.Series, periods_per_year: int) -> dict[str, float]:
    """Buy-and-hold statistics of one asset, as in the paper's Table 2."""
    growth = float(np.prod(1.0 + returns.to_numpy()))
    return {
        "annualised_return": growth ** (periods_per_year / len(returns)) - 1.0,
        "volatility": float(returns.std() * np.sqrt(periods_per_year)),
        "sharpe": float(qs.stats.sharpe(returns, periods=periods_per_year)),
        "max_drawdown": float(qs.stats.max_drawdown(returns)),
    }
