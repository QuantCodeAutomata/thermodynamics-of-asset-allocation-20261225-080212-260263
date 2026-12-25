"""Equity-bond portfolio, SPY and BSV (Sec. 4.2, Figure 7 and Table 3).

Run from the repository root: ``python -m exp.exp4``.
"""

from pathlib import Path

import pandas as pd

from data.data_loader import load_case_study_data, load_macro_series
from src import config
from src.case_study import run_case_study, save_temperature_profile
from src.reporting import RESULTS_DIR, save_table


def run(output_dir: Path = RESULTS_DIR) -> dict[str, pd.DataFrame]:
    """Load the data, record its statistics and run the three frameworks."""
    save_temperature_profile(*load_macro_series(), config.EXP4_PERIODS, "exp4", output_dir)
    data = load_case_study_data(config.EQUITY_BOND_TICKERS)
    save_table(data["asset_statistics"], "exp4_assets", output_dir)
    save_table(data["sources"], "exp4_data", output_dir)
    return run_case_study(
        data["close"], data["epu"], data["fsi"],
        name="exp4",
        title="Equity-bond portfolio (SPY, BSV)",
        paper_metrics=config.PAPER_EXP4_METRICS,
        paper_weights=config.PAPER_EXP4_AVG_WEIGHTS,
        regimes=config.EXP4_PERIODS,
        alternatives={
            "standard-deviation risk term": (data["close"], config.SENSITIVITY_RISK_FORM),
            "dividend-adjusted prices": (
                data["close_other_convention"], config.BACKTEST_RISK_FORM
            ),
        },
        output_dir=output_dir,
    )


if __name__ == "__main__":
    for key, table in run().items():
        print(f"\n== {key}\n{table.to_string(index=False)}")
