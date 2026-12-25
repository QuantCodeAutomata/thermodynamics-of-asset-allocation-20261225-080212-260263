import numpy as np
import pandas as pd
import pytest

from src import config
from src.backtest import (
    HEURISTIC,
    MARKOWITZ,
    STRATEGIES,
    THERMODYNAMIC,
    daily_returns,
    run_backtest,
    strategy_returns,
)
from src.metrics import additive_drawdown, asset_summary, performance_summary
from src.temperatures import as_of, build_temperatures, positive_z_score


def _temperatures(index: pd.DatetimeIndex, t_all: float, t_ret: float) -> pd.DataFrame:
    return pd.DataFrame({"t_all": t_all, "t_ret": t_ret}, index=index)


def test_positive_z_score_uses_theoretical_moments() -> None:
    values = positive_z_score(np.array([60.0, 100.0, 180.0]), config.EPU_MEAN, config.EPU_STD)
    np.testing.assert_allclose(values, [0.0, 0.0, 2.0])


def test_as_of_respects_publication_lag() -> None:
    series = pd.Series([1.0, 2.0], index=pd.to_datetime(["2020-01-03", "2020-01-10"]))
    dates = pd.to_datetime(["2020-01-09", "2020-01-15", "2020-01-16"])
    np.testing.assert_allclose(as_of(series, dates, 6), [1.0, 1.0, 2.0])


def test_as_of_fails_before_first_publication() -> None:
    series = pd.Series([1.0], index=pd.to_datetime(["2020-01-03"]))
    with pytest.raises(ValueError):
        as_of(series, pd.to_datetime(["2020-01-02"]), 0)


def test_build_temperatures_lags_both_series() -> None:
    dates = pd.to_datetime(["2020-03-12"])
    epu = pd.Series([140.0, 500.0], index=pd.to_datetime(["2020-03-11", "2020-03-12"]))
    fsi = pd.Series([0.5, 4.0], index=pd.to_datetime(["2020-02-28", "2020-03-13"]))
    table = build_temperatures(epu, fsi, dates)
    assert table["t_all"].iloc[0] == pytest.approx(1.0)
    assert table["t_ret"].iloc[0] == pytest.approx(0.5)


def test_daily_returns_reject_gaps() -> None:
    close = pd.DataFrame({"A": [1.0, np.nan, 2.0]})
    with pytest.raises(ValueError):
        daily_returns(close)


def test_backtest_weights_have_no_look_ahead(synthetic_returns: pd.DataFrame) -> None:
    temps = _temperatures(synthetic_returns.index, 1.0, 0.5)
    base = run_backtest(synthetic_returns, temps, n_starts=2)
    cut = 75
    changed = synthetic_returns.copy()
    changed.iloc[cut:] = changed.iloc[cut:].to_numpy()[::-1] * 3.0
    other = run_backtest(changed, temps, n_starts=2)
    for name in STRATEGIES:
        before = base[name].loc[: synthetic_returns.index[cut - 1]]
        np.testing.assert_allclose(before, other[name].loc[before.index], atol=1e-10)


def test_backtest_shapes_constraints_and_windows(synthetic_returns: pd.DataFrame) -> None:
    temps = _temperatures(synthetic_returns.index, 0.0, 0.0)
    weights = run_backtest(synthetic_returns, temps, n_starts=2)
    for name, table in weights.items():
        assert table.index[0] == synthetic_returns.index[config.MIN_WINDOW - 1]
        np.testing.assert_allclose(table.sum(axis=1), 1.0)
        floor = config.HEURISTIC_MIN_WEIGHT if name == HEURISTIC else 0.0
        assert (table.to_numpy() >= floor - 1e-9).all()
    # without temperatures the thermodynamic portfolio is the Markowitz portfolio
    np.testing.assert_allclose(weights[MARKOWITZ], weights[THERMODYNAMIC], atol=1e-6)


def test_high_allocation_temperature_approaches_equal_weights(
    synthetic_returns: pd.DataFrame,
) -> None:
    temps = _temperatures(synthetic_returns.index, 1000.0, 0.0)
    weights = run_backtest(synthetic_returns, temps, n_starts=2, strategies=(THERMODYNAMIC,))
    np.testing.assert_allclose(weights[THERMODYNAMIC], 0.5, atol=0.01)


def test_strategy_returns_earn_the_next_day(synthetic_returns: pd.DataFrame) -> None:
    index = synthetic_returns.index
    weights = pd.DataFrame(0.0, index=index[59:], columns=synthetic_returns.columns)
    weights["EQUITY"] = 1.0
    weights.loc[index[59], :] = [1.0, 0.0]
    result = strategy_returns(weights, synthetic_returns)
    assert result.index[0] == index[60]
    assert result.iloc[0] == pytest.approx(synthetic_returns["BOND"].iloc[60])
    assert result.iloc[1] == pytest.approx(synthetic_returns["EQUITY"].iloc[61])
    assert len(result) == len(index) - 60


def test_uncompounded_metrics_on_known_series() -> None:
    returns = pd.Series(
        [0.02, -0.03, -0.01, 0.05], index=pd.bdate_range("2020-01-01", periods=4)
    )
    summary = performance_summary(returns, 252)
    assert summary["cumulative_return"] == pytest.approx(0.03)
    assert summary["max_drawdown"] == pytest.approx(-0.04)
    assert summary["calmar"] == pytest.approx(returns.mean() * 252 / 0.04)
    assert summary["sharpe"] == pytest.approx(returns.mean() / returns.std() * np.sqrt(252))
    downside = np.sqrt((returns[returns < 0] ** 2).sum() / len(returns))
    assert summary["sortino"] == pytest.approx(returns.mean() / downside * np.sqrt(252))


def test_drawdown_counts_a_loss_from_the_start() -> None:
    returns = pd.Series([-0.05, 0.01])
    assert additive_drawdown(returns).min() == pytest.approx(-0.05)


def test_asset_summary_compounds() -> None:
    returns = pd.Series([0.1, -0.1] * 126, index=pd.bdate_range("2020-01-01", periods=252))
    summary = asset_summary(returns, 252)
    assert summary["annualised_return"] == pytest.approx(0.99**126 - 1)
    assert -1.0 < summary["max_drawdown"] < 0.0


def test_metrics_reject_short_or_missing_input() -> None:
    with pytest.raises(ValueError):
        performance_summary(pd.Series([0.1]), 252)
    with pytest.raises(ValueError):
        performance_summary(pd.Series([0.1, np.nan]), 252)
