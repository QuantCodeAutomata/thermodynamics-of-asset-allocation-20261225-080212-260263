"""Three-bond portfolio at finite allocation temperature (Sec. 3.2, Figure 2).

Run from the repository root: ``python -m exp.exp2``.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src import config
from src.entropy import allocation_entropy
from src.moments import Moments, moments_from_marginals
from src.optimizer import solve_allocation
from src.reporting import RESULTS_DIR, save_figure, save_table


def bond_moments() -> Moments:
    """The three Gaussian, uncorrelated bonds of Sec. 3.1."""
    return moments_from_marginals(config.BOND_MU, config.BOND_SIGMA, np.zeros(3), np.full(3, 3.0))


def plot_temperature_path(moments: Moments) -> plt.Figure:
    """Weights against the allocation temperature on a logarithmic axis."""
    grid = np.logspace(-3, 2, 61)
    path = np.array(
        [solve_allocation(moments, config.SIM_B, t_all=t, n_starts=2) for t in grid]
    )
    figure, axis = plt.subplots(figsize=(8, 4.5))
    for i in range(path.shape[1]):
        axis.semilogx(grid, path[:, i], label=f"Bond {i + 1}")
    axis.axhline(1 / 3, color="grey", linestyle=":", label="equal weights")
    axis.set_title("Entropy-driven diversification of the three-bond portfolio")
    axis.set_xlabel("allocation temperature T_all")
    axis.set_ylabel("portfolio weight")
    axis.legend()
    return figure


def run(output_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    """Solve every allocation temperature, with and without return temperature.

    Returns:
        One row per T_all with the weights, the paper's weights, the allocation
        entropy and the largest weight change caused by the return entropy.
    """
    moments = bond_moments()
    rows = []
    for t_all in (0.0, *config.BOND_T_ALL_GRID):
        weights = solve_allocation(
            moments, config.SIM_B, t_all=t_all, n_starts=config.BOND_N_STARTS
        )
        with_return = solve_allocation(
            moments, config.SIM_B, t_all=t_all, t_ret=config.BOND_T_RET_CHECK,
            n_starts=config.BOND_N_STARTS,
        )
        paper = config.PAPER_EXP2_WEIGHTS.get(t_all, config.PAPER_EXP1_WEIGHTS)
        row = {"t_all": t_all}
        row.update({f"w_{i + 1}": w for i, w in enumerate(weights)})
        row.update({f"paper_w_{i + 1}": w for i, w in enumerate(paper)})
        row["allocation_entropy"] = allocation_entropy(weights)
        row["max_change_with_t_ret"] = float(np.max(np.abs(with_return - weights)))
        rows.append(row)
    table = pd.DataFrame(rows)
    save_table(table, "exp2_weights", output_dir)
    save_figure(plot_temperature_path(moments), "exp2_temperature_path", output_dir)
    return table


if __name__ == "__main__":
    print(run().to_string(index=False))
