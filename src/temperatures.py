"""Point-in-time temperatures from the EPU and FSI series (Sec. 4.1)."""

import numpy as np
import pandas as pd

from src import config


def positive_z_score(values: np.ndarray, mean: float, std: float) -> np.ndarray:
    """max(0, (x - mean) / std) with the theoretical mean and standard deviation."""
    if std <= 0:
        raise ValueError("std must be positive")
    return np.maximum(0.0, (np.asarray(values, dtype=float) - mean) / std)


def as_of(series: pd.Series, dates: pd.DatetimeIndex, lag_days: int) -> pd.Series:
    """Latest observation of ``series`` published on or before each date.

    An observation dated d is treated as published on d + ``lag_days``.
    """
    observed = series.dropna().sort_index()
    published = pd.DataFrame(
        {"date": observed.index + pd.Timedelta(days=lag_days), "value": observed.to_numpy()}
    )
    merged = pd.merge_asof(
        pd.DataFrame({"date": dates}).astype("datetime64[ns]"),
        published.astype({"date": "datetime64[ns]"}),
        on="date",
    )
    if merged["value"].isna().any():
        first = merged.loc[merged["value"].isna(), "date"].iloc[0]
        raise ValueError(f"no published observation available on {first.date()}")
    return pd.Series(merged["value"].to_numpy(), index=dates)


def build_temperatures(epu: pd.Series, fsi: pd.Series, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Columns ``t_all`` (from EPU) and ``t_ret`` (from FSI) for each trading date."""
    return pd.DataFrame(
        {
            "t_all": positive_z_score(
                as_of(epu, dates, config.EPU_LAG_DAYS), config.EPU_MEAN, config.EPU_STD
            ),
            "t_ret": positive_z_score(
                as_of(fsi, dates, config.FSI_LAG_DAYS), config.FSI_MEAN, config.FSI_STD
            ),
        },
        index=dates,
    )
