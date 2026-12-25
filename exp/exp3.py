"""Three assets with skewness and kurtosis at finite temperatures (Sec. 3.3, Figures 3-5).

Run from the repository root: ``python -m exp.exp3``.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.entropy import return_entropy
from src.free_energy import free_energy_and_gradient
from src.moments import Moments, moments_from_marginals
from src.optimizer import solve_allocation
from src.reporting import RESULTS_DIR, plot_weight_bars, save_figure, save_table

ASSETS = ["Bond", "Stocks", "VC"]
# Readings of the skewness and kurtosis terms of the return entropy.
SHAPE_READINGS = {"tensor contraction (Eq. 2.12)": False, "portfolio moments (Eq. 2.8)": True}


def asset_moments() -> Moments:
    """The bond-like, stock-like and VC-like assets of Eq. 3.18."""
    return moments_from_marginals(
        config.ASSET_MU, config.ASSET_SIGMA, config.ASSET_NU3, config.ASSET_NU4
    )


def stationarity_at_paper_weights(moments: Moments) -> pd.DataFrame:
    """Marginal free energy dF/dw_i of each asset at the reported weights.

    A minimum on the simplex has the same dF/dw on every held asset and no
    smaller value on an asset with zero weight.

    Returns:
        One row per (T_all, T_ret) setting.
    """
    rows = []
    for t_all, t_ret in config.ASSET_TEMPERATURES:
        paper = np.array(config.PAPER_EXP3_WEIGHTS[(t_all, t_ret)])
        _, gradient = free_energy_and_gradient(
            paper / paper.sum(), moments, config.SIM_B, t_all=t_all, t_ret=t_ret
        )
        row = {"t_all": t_all, "t_ret": t_ret}
        row.update({f"dF_dw_{a}": g for a, g in zip(ASSETS, gradient)})
        rows.append(row)
    return pd.DataFrame(rows)


def run(output_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    """Solve the three temperature settings under both readings of the penalty.

    The rows of the reading "tensor contraction (Eq. 2.12)" are the main result;
    the other reading is a sensitivity check.

    Returns:
        One row per (reading, T_all, T_ret).
    """
    moments = asset_moments()
    rows = []
    for reading, normalise in SHAPE_READINGS.items():
        for t_all, t_ret in config.ASSET_TEMPERATURES:
            weights = solve_allocation(
                moments, config.SIM_B, t_all=t_all, t_ret=t_ret,
                n_starts=config.ASSET_N_STARTS, normalise_shape=normalise,
            )
            paper = config.PAPER_EXP3_WEIGHTS[(t_all, t_ret)]
            row = {"reading": reading, "t_all": t_all, "t_ret": t_ret}
            row.update({f"w_{a}": w for a, w in zip(ASSETS, weights)})
            row.update({f"paper_w_{a}": w for a, w in zip(ASSETS, paper)})
            row["return_entropy"] = return_entropy(weights, moments, normalise)
            rows.append(row)
    table = pd.DataFrame(rows)
    save_table(table, "exp3_weights", output_dir)
    save_table(stationarity_at_paper_weights(moments), "exp3_stationarity", output_dir)

    main = table[table["reading"] == next(iter(SHAPE_READINGS))]
    labels, values = [], []
    for _, row in main.iterrows():
        setting = f"T_all={row.t_all:g}, T_ret={row.t_ret:g}"
        labels += [setting, f"paper\n{setting}"]
        values += [[row[f"w_{a}"] for a in ASSETS], [row[f"paper_w_{a}"] for a in ASSETS]]
    chart = pd.DataFrame(np.array(values), index=labels, columns=ASSETS)
    save_figure(plot_weight_bars(chart, "Three assets with higher moments"),
                "exp3_weights", output_dir)
    return table


if __name__ == "__main__":
    print(run().to_string(index=False))
