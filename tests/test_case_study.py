"""The case-study pipeline on synthetic inputs, and on a market-data slice."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from data.data_loader import _tidy
from src import config
from src.backtest import STRATEGIES, THERMODYNAMIC
from src.case_study import run_case_study, save_temperature_profile

PAPER_METRICS = {name: {"sharpe": 0.5} for name in STRATEGIES}


def _synthetic_inputs() -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    rng = np.random.default_rng(1)
    dates = pd.bdate_range("2020-01-01", periods=100)
    returns = rng.normal([0.0001, 0.0005], [0.002, 0.012], size=(100, 2))
    close = pd.DataFrame(100 * np.cumprod(1 + returns, axis=0), index=dates, columns=["B", "E"])
    macro_dates = pd.date_range("2019-12-01", dates[-1])
    epu = pd.Series(180.0, index=macro_dates)
    fsi = pd.Series(-1.0, index=macro_dates)
    return close, epu, fsi


def _run(close: pd.DataFrame, epu: pd.Series, fsi: pd.Series, out: Path) -> dict:
    weights = {name: (0.5, 0.5) for name in STRATEGIES}
    return run_case_study(
        close, epu, fsi, name="case", title="case", paper_metrics=PAPER_METRICS,
        paper_weights=weights, regimes={"spring": ("2020-04-01", "2020-04-30")},
        output_dir=out, n_starts=2,
    )


def test_case_study_outputs_are_aggregates(tmp_path: Path) -> None:
    result = _run(*_synthetic_inputs(), tmp_path)
    assert list(result["metrics"]["portfolio"]) == list(STRATEGIES)
    np.testing.assert_allclose(result["weights"][["B", "E"]].sum(axis=1), 1.0)
    periods = result["regimes"]
    assert set(periods["period"]) == {"full sample", "spring"}
    assert periods["mean_t_all"].eq(2.0).all() and periods["mean_t_ret"].eq(0.0).all()
    for name in ("metrics", "average_weights", "comparison", "periods"):
        assert len(pd.read_csv(tmp_path / f"case_{name}.csv")) <= 30
    assert (tmp_path / "case_allocations.png").exists()
    assert (tmp_path / "case_performance.png").exists()


def test_allocation_temperature_moves_weights_toward_equal(tmp_path: Path) -> None:
    result = _run(*_synthetic_inputs(), tmp_path)
    weights = result["weights"].set_index("portfolio")
    thermo = weights.loc[THERMODYNAMIC, "B"]
    assert abs(thermo - 0.5) < abs(weights.loc["Markowitz", "B"] - 0.5)


def test_tidy_reads_wide_multi_ticker_rows() -> None:
    wide = pd.DataFrame(
        {
            "timestamp": ["2024-01-02T05:00:00+00:00", "2024-01-03T05:00:00+00:00"],
            **{f"AAA_{f}": [1.0, 2.0] for f in ("open", "high", "low", "close", "volume")},
            **{f"bbb_{f}": [3.0, None] for f in ("open", "high", "low", "close", "volume")},
        }
    )
    bars = _tidy(wide, [{"ticker": "AAA", "alias": "aaa"}, {"ticker": "BBB", "alias": "bbb"}])
    assert bars["ticker"].tolist() == ["AAA", "AAA", "BBB"]
    assert bars["date"].iloc[0] == pd.Timestamp("2024-01-02")


def test_sensitivity_table_has_one_row_per_variant_and_portfolio(tmp_path: Path) -> None:
    close, epu, fsi = _synthetic_inputs()
    result = run_case_study(
        close, epu, fsi, name="case", title="case", paper_metrics=PAPER_METRICS,
        paper_weights={name: (0.5, 0.5) for name in STRATEGIES}, regimes={},
        alternatives={"variance": (close, "variance"), "std": (close, "std")},
        output_dir=tmp_path, n_starts=2,
    )
    table = result["sensitivity"].set_index(["variant", "portfolio"])
    assert len(table) == 2 * len(STRATEGIES)
    # the identical setting reproduces the main metrics
    main = result["metrics"].set_index("portfolio")
    np.testing.assert_allclose(table.loc["variance", "sharpe"], main["sharpe"], atol=1e-8)
    np.testing.assert_allclose(table[["weight_B", "weight_E"]].sum(axis=1), 1.0)
    assert (tmp_path / "case_sensitivity.csv").exists()


@pytest.mark.market_data
def test_market_slice_backtest(market_slice: dict, tmp_path: Path) -> None:
    close = market_slice["close"][list(config.EQUITY_BOND_TICKERS)]
    result = _run(close, market_slice["epu"], market_slice["fsi"], tmp_path)
    periods = result["regimes"].set_index(["period", "portfolio"])
    full = periods.loc["full sample"]
    # FSI and EPU both exceed their theoretical means during 2020
    assert full.loc[THERMODYNAMIC, "mean_t_all"] > 0
    assert full.loc[THERMODYNAMIC, "mean_t_ret"] > 0
    assert (result["weights"][["BSV", "SPY"]] >= 0).all().all()


def test_temperature_profile_by_period(tmp_path: Path) -> None:
    dates = pd.date_range(config.FRED_START, config.BACKTEST_END)
    epu = pd.Series(np.where(dates.year == 2020, 180.0, 60.0), index=dates)
    fsi = pd.Series(np.where(dates.year == 2022, 1.5, -0.5), index=dates)
    table = save_temperature_profile(
        epu, fsi, {"mid 2020": ("2020-06-01", "2020-06-30")}, "case", tmp_path
    ).set_index("period")
    assert table.loc["mid 2020", "mean_t_all"] == 2.0
    assert table.loc["mid 2020", "mean_t_ret"] == 0.0
    assert 0 < table.loc["full sample", "share_t_ret_positive"] < 1
