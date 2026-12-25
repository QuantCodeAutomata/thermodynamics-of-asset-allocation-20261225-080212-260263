"""Saving of aggregate result tables and static figures."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"


def save_table(table: pd.DataFrame, name: str, output_dir: Path = RESULTS_DIR) -> Path:
    """Write an aggregate table (rows are cases or portfolios) as CSV."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{name}.csv"
    table.to_csv(path, index=False, float_format="%.6f")
    return path


def save_figure(figure: plt.Figure, name: str, output_dir: Path = RESULTS_DIR) -> Path:
    """Write a figure as PNG and close it."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{name}.png"
    figure.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return path


def plot_weight_bars(weights: pd.DataFrame, title: str) -> plt.Figure:
    """Grouped bars of a (case x asset) weight table."""
    figure, axis = plt.subplots(figsize=(10, 4.5))
    weights.plot.bar(ax=axis, rot=0)
    axis.set_title(title)
    axis.set_xlabel("")
    axis.set_ylabel("portfolio weight")
    axis.set_ylim(0, 1.05)
    axis.legend(title="asset")
    for container in axis.containers:
        axis.bar_label(container, fmt="%.2f", fontsize=7)
    return figure


def plot_weight_history(weights: dict[str, pd.DataFrame], title: str) -> plt.Figure:
    """One stacked-area panel of weights over time per portfolio."""
    figure, axes = plt.subplots(len(weights), 1, figsize=(11, 3 * len(weights)), sharex=True)
    for axis, (name, table) in zip(axes, weights.items()):
        axis.stackplot(table.index, table.to_numpy().T, labels=table.columns)
        axis.set_title(name)
        axis.set_ylabel("weight")
        axis.set_ylim(0, 1)
    axes[0].legend(loc="upper left", ncol=len(weights[next(iter(weights))].columns))
    axes[-1].set_xlabel("decision date")
    figure.suptitle(title)
    figure.tight_layout()
    return figure


def plot_performance(
    curves: pd.DataFrame, drawdowns: pd.DataFrame, temperatures: pd.DataFrame, title: str
) -> plt.Figure:
    """Uncompounded PnL, drawdown and temperature panels over time."""
    figure, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    curves.plot(ax=axes[0])
    axes[0].set_ylabel("cumulative PnL (uncompounded)")
    drawdowns.plot(ax=axes[1], legend=False)
    axes[1].set_ylabel("drawdown")
    temperatures.rename(columns={"t_all": "T_alloc (EPU)", "t_ret": "T_ret (FSI)"}).plot(ax=axes[2])
    axes[2].set_ylabel("temperature")
    axes[2].set_xlabel("date")
    figure.suptitle(title)
    figure.tight_layout()
    return figure
