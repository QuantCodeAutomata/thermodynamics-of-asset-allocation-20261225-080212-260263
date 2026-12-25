"""One wealth-management case study (Sec. 4): backtest, tables and figures.

Every table written here aggregates over time: its rows are portfolios,
assets, periods of the paper or parameter settings.
"""

from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.backtest import STRATEGIES, THERMODYNAMIC, daily_returns, run_backtest, strategy_returns
from src.metrics import additive_drawdown, performance_summary
from src.reporting import (
    RESULTS_DIR,
    plot_performance,
    plot_weight_history,
    save_figure,
    save_table,
)
from src.temperatures import build_temperatures, temperature_periods


def save_temperature_profile(
    epu: pd.Series,
    fsi: pd.Series,
    regimes: Mapping[str, tuple[str, str]],
    name: str,
    output_dir: Path = RESULTS_DIR,
) -> pd.DataFrame:
    """Save ``{name}_temperatures``: temperatures on weekdays of the sample, by period."""
    weekdays = pd.bdate_range(config.BACKTEST_START, config.BACKTEST_END)
    table = temperature_periods(build_temperatures(epu, fsi, weekdays), regimes)
    save_table(table, f"{name}_temperatures", output_dir)
    return table


def average_weights(weights: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Mean weight of every asset per portfolio over the holding period."""
    rows = [{"portfolio": name, **table.mean().to_dict()} for name, table in weights.items()]
    return pd.DataFrame(rows)


def performance_table(
    weights: Mapping[str, pd.DataFrame], returns: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Metrics per portfolio, and the daily return series behind them."""
    series = pd.DataFrame(
        {name: strategy_returns(table, returns) for name, table in weights.items()}
    )
    rows = [
        {"portfolio": name, **performance_summary(series[name], config.PERIODS_PER_YEAR)}
        for name in series.columns
    ]
    return pd.DataFrame(rows), series


def regime_table(
    weights: Mapping[str, pd.DataFrame],
    temperatures: pd.DataFrame,
    regimes: Mapping[str, tuple[str, str]],
) -> pd.DataFrame:
    """Mean weights and temperatures of each portfolio inside each named period."""
    first = next(iter(weights.values())).index
    periods = {"full sample": (str(first[0].date()), str(first[-1].date())), **regimes}
    rows = []
    for period, (start, end) in periods.items():
        temps = temperatures.loc[first].loc[start:end]
        if temps.empty:
            continue
        for name, table in weights.items():
            rows.append(
                {
                    "period": period,
                    "portfolio": name,
                    "mean_t_all": temps["t_all"].mean(),
                    "mean_t_ret": temps["t_ret"].mean(),
                    **table.loc[start:end].mean().to_dict(),
                }
            )
    return pd.DataFrame(rows)


def sensitivity_table(
    variants: Mapping[str, tuple[pd.DataFrame, str]],
    temperatures: pd.DataFrame,
    *,
    min_window: int,
    n_starts: int,
) -> pd.DataFrame:
    """Metrics and average weights under alternative price tables and risk terms.

    Args:
        variants: ``{label: (close table, risk_form)}``, all on the same dates.
        temperatures: Temperatures on the dates of the daily returns.
        min_window: Return observations before the first decision.
        n_starts: Random starts per optimisation.

    Returns:
        One row per (variant, portfolio).
    """
    rows = []
    for label, (close, risk_form) in variants.items():
        returns = daily_returns(close)
        weights = run_backtest(
            returns, temperatures, risk_form=risk_form, min_window=min_window, n_starts=n_starts
        )
        metrics, _ = performance_table(weights, returns)
        averages = average_weights({name: table.iloc[:-1] for name, table in weights.items()})
        merged = metrics.merge(
            averages.rename(columns={ticker: f"weight_{ticker}" for ticker in close.columns}),
            on="portfolio",
        )
        rows.append(merged.assign(variant=label))
    table = pd.concat(rows, ignore_index=True)
    return table[["variant", *[c for c in table.columns if c != "variant"]]]


def compare_with_paper(
    table: pd.DataFrame, paper: Mapping[str, Mapping[str, float]], key: str = "portfolio"
) -> pd.DataFrame:
    """Long table of every metric next to the value the paper reports."""
    rows = []
    for _, row in table.iterrows():
        for metric, value in paper[row[key]].items():
            rows.append({key: row[key], "metric": metric, "paper": value, "replication": row[metric]})
    return pd.DataFrame(rows)


def run_case_study(
    close: pd.DataFrame,
    epu: pd.Series,
    fsi: pd.Series,
    *,
    name: str,
    title: str,
    paper_metrics: Mapping[str, Mapping[str, float]],
    paper_weights: Mapping[str, tuple[float, ...]],
    regimes: Mapping[str, tuple[str, str]],
    alternatives: Mapping[str, tuple[pd.DataFrame, str]] | None = None,
    output_dir: Path = RESULTS_DIR,
    min_window: int = config.MIN_WINDOW,
    n_starts: int = config.BACKTEST_N_STARTS,
) -> dict[str, pd.DataFrame]:
    """Backtest the three frameworks and save ``{name}_*`` tables and figures.

    Args:
        close: Closes (date x ticker), columns in the order of ``paper_weights``.
        epu: Economic Policy Uncertainty observations.
        fsi: Financial Stress Index observations.
        name: File prefix of the outputs.
        title: Figure title.
        paper_metrics: Reported metrics per portfolio.
        paper_weights: Reported average weights per portfolio.
        regimes: Named periods discussed by the paper.
        alternatives: Settings of the sensitivity table, see :func:`sensitivity_table`.
        output_dir: Directory of the outputs.
        min_window: Return observations before the first decision.
        n_starts: Random starts per optimisation.

    Returns:
        ``{"metrics", "weights", "regimes"}`` tables, and ``"sensitivity"`` when
        ``alternatives`` is given.
    """
    returns = daily_returns(close)
    temperatures = build_temperatures(epu, fsi, returns.index)
    weights = run_backtest(returns, temperatures, min_window=min_window, n_starts=n_starts)
    # The decision of the last day earns no return inside the sample.
    held = {strategy: table.iloc[:-1] for strategy, table in weights.items()}

    metrics, series = performance_table(weights, returns)
    averages = average_weights(held)
    paper_averages = {
        strategy: dict(zip(close.columns, values)) for strategy, values in paper_weights.items()
    }
    comparison = pd.concat(
        [
            compare_with_paper(metrics, paper_metrics),
            compare_with_paper(averages, paper_averages).assign(
                metric=lambda t: "average_weight_" + t["metric"]
            ),
        ],
        ignore_index=True,
    )
    by_period = regime_table(held, temperatures, regimes)

    save_table(metrics, f"{name}_metrics", output_dir)
    save_table(averages, f"{name}_average_weights", output_dir)
    save_table(comparison, f"{name}_comparison", output_dir)
    save_table(by_period, f"{name}_periods", output_dir)

    save_figure(
        plot_weight_history(held, f"{title}: allocations"), f"{name}_allocations", output_dir
    )
    curves = series.cumsum()
    drawdowns = series.apply(additive_drawdown)
    save_figure(
        plot_performance(curves, drawdowns, temperatures.loc[series.index], title),
        f"{name}_performance",
        output_dir,
    )
    assert np.allclose(averages[list(close.columns)].sum(axis=1), 1.0), "weights must sum to 1"
    assert list(metrics["portfolio"]) == list(STRATEGIES) and THERMODYNAMIC in weights
    result = {"metrics": metrics, "weights": averages, "regimes": by_period}
    if alternatives:
        result["sensitivity"] = sensitivity_table(
            alternatives, temperatures, min_window=min_window, n_starts=n_starts
        )
        save_table(result["sensitivity"], f"{name}_sensitivity", output_dir)
    return result
