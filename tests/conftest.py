"""Shared fixtures."""

import io
import os

import numpy as np
import pandas as pd
import pytest
from dotenv import load_dotenv

from data.data_loader import load_close_table, load_fred
from src import config as settings

# A reduced slice of the backtest universe: two years, four ETFs.
SLICE_TICKERS = ["BSV", "SPY", "HEFA", "HEEM"]
SLICE_START, SLICE_END = "2019-07-01", "2020-12-31"


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "market_data: needs the market-data API keys")


@pytest.fixture(scope="session")
def market_slice(request: pytest.FixtureRequest) -> dict:
    """Closes and FRED series of a reduced slice, cached between runs."""
    load_dotenv()
    if not os.environ.get("DATALOADER_API_KEY") or not os.environ.get("MASSIVE_API_KEY"):
        pytest.skip("DATALOADER_API_KEY / MASSIVE_API_KEY are not set")
    path = request.config.cache.mkdir("market_slice") / f"close_{SLICE_START}_{SLICE_END}.csv"
    if path.exists():
        close = pd.read_csv(path, index_col="date", parse_dates=["date"])
    else:
        close, _ = load_close_table(
            SLICE_TICKERS, SLICE_START, SLICE_END, adjust_dividends=settings.ADJUST_DIVIDENDS
        )
        path.write_text(close.to_csv())
    return {
        "close": close,
        "epu": load_fred("USEPUINDXD", "2019-06-01", SLICE_END),
        "fsi": load_fred("STLFSI4", "2019-06-01", SLICE_END),
    }


@pytest.fixture()
def synthetic_returns() -> pd.DataFrame:
    """Seeded daily returns of a low- and a high-volatility asset."""
    rng = np.random.default_rng(0)
    n_days = 90
    values = rng.standard_t(5, size=(n_days, 2)) * np.array([0.0015, 0.011]) + np.array(
        [0.0001, 0.0006]
    )
    return pd.DataFrame(
        values, index=pd.bdate_range("2020-01-01", periods=n_days), columns=["BOND", "EQUITY"]
    )
