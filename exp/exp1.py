"""Simulated three-bond portfolio at zero temperature (Sec. 3.1, Figure 1).

Run from the repository root: ``python -m exp.exp1``.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.free_energy import internal_energy
from src.moments import moments_from_marginals
from src.optimizer import solve_allocation, solve_linear_allocation
from src.reporting import RESULTS_DIR, plot_weight_bars, save_figure, save_table

ASSETS = ["Bond 1", "Bond 2", "Bond 3"]


def run(output_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    """Solve the separable and the portfolio-volatility objectives and save them.

    Returns:
        One row per case with the weights, the paper's weights and the free
        energy at both.
    """
    mu, sigma = np.array(config.BOND_MU), np.array(config.BOND_SIGMA)
    moments = moments_from_marginals(mu, sigma, np.zeros(3), np.full(3, 3.0))
    scores = mu - config.SIM_B * sigma

    linear = solve_linear_allocation(mu, sigma, config.SIM_B)
    portfolio = solve_allocation(moments, config.SIM_B, n_starts=config.BOND_N_STARTS)

    def separable_energy(w: np.ndarray) -> float:
        return float(-w @ scores)

    def portfolio_energy(w: np.ndarray) -> float:
        return internal_energy(w, moments, config.SIM_B, "std")

    cases = [
        ("A: separable (Eq. 3.1)", linear, np.array([0.0, 0.0, 1.0]), separable_energy),
        ("B: portfolio volatility (Eq. 3.6)", portfolio,
         np.array(config.PAPER_EXP1_WEIGHTS), portfolio_energy),
    ]
    rows = []
    for case, weights, paper, energy in cases:
        row = {"case": case}
        row.update({f"w_{i + 1}": w for i, w in enumerate(weights)})
        row.update({f"paper_w_{i + 1}": w for i, w in enumerate(paper)})
        row["free_energy"] = energy(weights)
        row["free_energy_at_paper_weights"] = energy(paper / paper.sum())
        rows.append(row)
    table = pd.DataFrame(rows)
    save_table(table, "exp1_weights", output_dir)

    chart = pd.DataFrame(
        [linear, portfolio, config.PAPER_EXP1_WEIGHTS],
        index=["separable", "portfolio volatility", "paper (Figure 1)"],
        columns=ASSETS,
    )
    save_figure(plot_weight_bars(chart, "Three bonds at zero temperature"),
                "exp1_weights", output_dir)
    return table


if __name__ == "__main__":
    print(run().to_string(index=False))
