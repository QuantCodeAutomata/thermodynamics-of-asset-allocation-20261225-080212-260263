"""Geographical allocation, SPY, HEFA and HEEM (Sec. 4.3, Figure 8 and Table 4).

Run from the repository root: ``python -m exp.exp5``.
"""

from pathlib import Path

import pandas as pd

from data.data_loader import load_case_study_data, load_macro_series
from src import config
from src.case_study import run_case_study, save_temperature_profile
from src.reporting import RESULTS_DIR, save_table


def run(output_dir: Path = RESULTS_DIR) -> dict[str, pd.DataFrame]:
    """Load the data, record its statistics and run the three frameworks."""
    save_temperature_profile(*load_macro_series(), config.EXP5_PERIODS, "exp5", output_dir)
    data = load_case_study_data(config.GEOGRAPHY_TICKERS)
    save_table(data["asset_statistics"], "exp5_assets", output_dir)
    save_table(data["sources"], "exp5_data", output_dir)
    return run_case_study(
        data["close"], data["epu"], data["fsi"],
        name="exp5",
        title="Geographical allocation (SPY, HEFA, HEEM)",
        paper_metrics=config.PAPER_EXP5_METRICS,
        paper_weights=config.PAPER_EXP5_AVG_WEIGHTS,
        regimes=config.EXP5_PERIODS,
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
