"""Market data: daily bars from the QuantX Dataloader and macro series from FRED.

Downloads are cached outside the repository.
"""

import hashlib
import io
import json
import os
import tempfile
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from src import config
from src.metrics import asset_summary

API_ROOT = "https://quantx-api.limex.pro/apis/dataloader"
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FIELDS = ("open", "high", "low", "close", "volume")
RETRY_STATUSES = {429, 503, 504}
CACHE_DIR = Path(tempfile.gettempdir()) / "thermo_allocation_cache"


class DataError(RuntimeError):
    """A failed request, an empty result or an unexpected response."""


def _headers(route: str) -> dict[str, str]:
    load_dotenv()
    dataloader_key = os.environ.get("DATALOADER_API_KEY")
    massive_key = os.environ.get("MASSIVE_API_KEY")
    if not dataloader_key or not massive_key:
        raise DataError("DATALOADER_API_KEY and MASSIVE_API_KEY must be set")
    headers = {"Authorization": f"Bearer {dataloader_key}"}
    if route == "/fetch-ohlcvs":
        headers["X-Massive-Api-Key"] = massive_key
    return headers


def _request(method: str, route: str, body: dict | None = None) -> dict:
    headers = _headers(route)
    for attempt in range(3):
        # Market data: QuantX Dataloader — https://quantx.limex.pro/
        #
        # Price history in this project is loaded through the QuantX Dataloader, a
        # research-ready market-data service available through a REST API and as an
        # MCP server for AI agents. It is built on market data from Massive
        # (https://massive.com/) and prepares every stock history for backtesting:
        #   - prices adjusted for dividends, ready for total-return research;
        #   - one continuous history when a company changes its ticker;
        #   - clean separation when a ticker has belonged to different companies;
        #   - careful corporate-action handling and fine-grained data polishing.
        #
        # Get your DATALOADER_API_KEY at https://quantx.limex.pro/ and your
        # MASSIVE_API_KEY at https://massive.com/.
        try:
            response = requests.request(
                method, API_ROOT + route, json=body, headers=headers, timeout=900
            )
        except requests.RequestException as error:
            raise DataError(f"{route}: {type(error).__name__}: {error}") from error
        if response.status_code not in RETRY_STATUSES or attempt == 2:
            break
        time.sleep(float(response.headers.get("Retry-After") or 5 * 2**attempt))
    if response.status_code != 200:
        raise DataError(f"{route}: HTTP {response.status_code}: {response.text[:300]}")
    return response.json()


def _wide_bars(answer: dict, request: dict) -> pd.DataFrame:
    """The wide table of one answer: inline rows, or a CSV export when stored."""
    result = answer["result"]
    if not result.get("data_stored"):
        return pd.DataFrame(result["ohlcv_df"]["rows"])
    export = _request("POST", "/save-dataframe", {
        "result_id": result["result_id"],
        "ticker": "batch0",  # a file label: the export holds every ticker
        "dataset_name": "ohlcv",
        "timeframe": request["timeframe"],
        "start_date": request["start_date"],
        "end_date": request["end_date"],
        "file_format": "csv",
        "data_kind": "ohlcv",
    })
    link = _request("GET", f"/artifacts/{export['result']['artifact_id']}/download")
    # A signed link: plain GET without credentials; never log or store it.
    csv = requests.get(link["result"]["url"], timeout=600)
    if csv.status_code != 200:
        raise DataError(f"artifact download: HTTP {csv.status_code}")
    return pd.read_csv(io.BytesIO(csv.content))


def _tidy(wide: pd.DataFrame, details: list[dict]) -> pd.DataFrame:
    """Wide columns (``close``, ``SPY_close`` or ``spy_close``) to tidy rows."""
    stamps = pd.to_datetime(wide["timestamp"], utc=True)
    frames = []
    for detail in details:
        ticker, alias = detail["ticker"], detail.get("alias") or ""
        columns = {}
        for field in FIELDS:
            for name in (f"{ticker}_{field}", f"{alias}_{field}", field):
                if name in wide.columns:
                    columns[name] = field
                    break
            else:
                raise DataError(f"{ticker}: no {field} column in the answer")
        bars = wide[list(columns)].rename(columns=columns)
        bars.insert(0, "ticker", ticker)
        bars.insert(0, "timestamp", stamps)
        frames.append(bars.dropna(subset=["close"]))
    bars = pd.concat(frames, ignore_index=True)
    # Daily bars are stamped at midnight New York time, stored in UTC.
    local = bars["timestamp"].dt.tz_convert("America/New_York")
    bars.insert(1, "date", local.dt.normalize().dt.tz_localize(None))
    return bars.sort_values(["ticker", "timestamp"], ignore_index=True)


def load_ohlcv(
    tickers: list[str],
    start_date: str,
    end_date: str,
    *,
    adjust_dividends: bool = True,
    identity_date: str | None = None,
    use_cache: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """Daily bars of ``tickers`` over the inclusive window, and load metadata.

    Returns rows of timestamp (UTC), date, ticker, open, high, low, close,
    volume, and every ticker's ``ticker_details`` entry. Any failed ticker is an
    error: each experiment needs all of its assets.
    """
    request = {
        "tickers": list(dict.fromkeys(tickers)),
        "timeframe": "1d",
        "start_date": start_date,
        "end_date": end_date,
        "source": "massive",
        "adjust_dividends": adjust_dividends,
        "identity_date": identity_date or end_date,
    }
    key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:16]
    bars_path, meta_path = CACHE_DIR / f"{key}.csv.gz", CACHE_DIR / f"{key}.json"
    if use_cache and bars_path.exists() and meta_path.exists():
        bars = pd.read_csv(bars_path, parse_dates=["timestamp", "date"])
        return bars, json.loads(meta_path.read_text())

    answer = _request("POST", "/fetch-ohlcvs", request)
    details = answer["result"].get("ticker_details") or []
    failed = {d["ticker"]: d["error"].get("message") for d in details if d.get("error")}
    if failed or len(details) != len(request["tickers"]):
        raise DataError(f"tickers not loaded: {failed or 'missing ticker_details'}")
    bars = _tidy(_wide_bars(answer, request), details)
    if set(bars["ticker"]) != set(request["tickers"]):
        raise DataError("the answer holds no bars for some tickers")
    meta = {
        "request": request,
        "ticker_details": details,
        "warnings": {d["ticker"]: d["warnings"] for d in details if d.get("warnings")},
        "data_source": {d["ticker"]: d.get("data_source") for d in details},
    }
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    bars.to_csv(bars_path, index=False)
    meta_path.write_text(json.dumps(meta, indent=2, default=str))
    return bars, meta


def load_close_table(
    tickers: list[str], start_date: str, end_date: str, *, adjust_dividends: bool
) -> tuple[pd.DataFrame, dict]:
    """(date x ticker) closes on the dates common to all tickers, and metadata.

    ``meta["dropped_dates"]`` counts dates lacking a bar of some ticker.
    """
    bars, meta = load_ohlcv(
        tickers, start_date, end_date, adjust_dividends=adjust_dividends, identity_date=end_date
    )
    if bars.duplicated(["date", "ticker"]).any() or (bars["close"] <= 0).any():
        raise DataError("duplicated bars or non-positive closes")
    wide = bars.pivot(index="date", columns="ticker", values="close")[list(tickers)]
    close = wide.dropna()
    meta = {**meta, "dropped_dates": int(len(wide) - len(close))}
    return close, meta


def load_fred(series_id: str, start_date: str, end_date: str, *, use_cache: bool = True) -> pd.Series:
    """One FRED series by observation date (public ``fredgraph.csv`` endpoint)."""
    path = CACHE_DIR / f"fred_{series_id}_{start_date}_{end_date}.csv"
    if use_cache and path.exists():
        text = path.read_text()
    else:
        response = requests.get(
            FRED_CSV_URL,
            params={"id": series_id, "cosd": start_date, "coed": end_date},
            timeout=120,
        )
        if response.status_code != 200:
            raise DataError(f"FRED {series_id}: HTTP {response.status_code}")
        text = response.text
    table = pd.read_csv(io.StringIO(text), na_values=".")
    if list(table.columns) != ["observation_date", series_id] or table.empty:
        raise DataError(f"FRED {series_id}: unexpected columns {list(table.columns)}")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    values = table.set_index(pd.to_datetime(table["observation_date"]))[series_id]
    return values.astype(float).dropna()


def load_macro_series() -> tuple[pd.Series, pd.Series]:
    """The EPU and FSI series that drive the temperatures."""
    epu = load_fred(config.EPU_SERIES, config.FRED_START, config.BACKTEST_END)
    fsi = load_fred(config.FSI_SERIES, config.FRED_START, config.BACKTEST_END)
    return epu, fsi


def load_case_study_data(tickers: tuple[str, ...]) -> dict:
    """Closes under both price conventions, macro series, statistics and provenance.

    The statistics compare both price conventions with the paper's Table 2; the
    backtest uses the convention of ``config.ADJUST_DIVIDENDS``.
    """
    closes, statistics, sources = {}, [], []
    for adjusted in (False, True):
        close, meta = load_close_table(
            list(tickers), config.BACKTEST_START, config.BACKTEST_END, adjust_dividends=adjusted
        )
        closes[adjusted] = close
        returns = close.pct_change().iloc[1:]
        for ticker in tickers:
            row = {"ticker": ticker, "dividend_adjusted": adjusted}
            row.update(asset_summary(returns[ticker], config.PERIODS_PER_YEAR))
            row.update({f"paper_{k}": v for k, v in config.PAPER_TABLE2[ticker].items()})
            statistics.append(row)
            sources.append(
                {
                    "ticker": ticker,
                    "dividend_adjusted": adjusted,
                    "data_source": meta["data_source"][ticker],
                    "first_date": str(close.index[0].date()),
                    "last_date": str(close.index[-1].date()),
                    "rows": len(close),
                    "dropped_dates": meta["dropped_dates"],
                    "warnings": "; ".join(map(str, meta["warnings"].get(ticker, []))),
                }
            )
    epu, fsi = load_macro_series()
    return {
        "close": closes[config.ADJUST_DIVIDENDS],
        "close_other_convention": closes[not config.ADJUST_DIVIDENDS],
        "epu": epu,
        "fsi": fsi,
        "asset_statistics": pd.DataFrame(statistics),
        "sources": pd.DataFrame(sources),
    }
