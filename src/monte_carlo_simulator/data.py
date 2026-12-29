"""Market data retrieval, resampling, and log-return preparation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal, cast

import numpy as np
import pandas as pd
import yfinance as yf

Frequency = Literal["D", "W", "M"]
PriceBasis = Literal["Adj Close", "Close"]

DEFAULT_TICKER = "^JKSE"
PERIODS_PER_YEAR: dict[Frequency, int] = {"D": 252, "W": 52, "M": 12}
_RESAMPLE_RULES: dict[Frequency, str] = {"W": "W-FRI", "M": "ME"}


@dataclass(frozen=True)
class AssetData:
    """Standardized single-asset price and log-return bundle.

    Attributes:
        ticker: Normalized uppercase ticker symbol.
        prices: Date-indexed DataFrame with one float column named after ticker.
        log_returns: Date-indexed DataFrame of period decimal log returns.
        spot_price: Latest positive price observation (S_0).
        currency: Optional ISO currency code reported by yfinance.
        periods_per_year: Annualization factor used for return/horizon scaling.
        frequency: Selected observation frequency ("D", "W", or "M").
        price_basis: Selected price column ("Adj Close" or "Close").
    """

    ticker: str
    prices: pd.DataFrame
    log_returns: pd.DataFrame
    spot_price: float
    currency: str | None
    periods_per_year: int
    frequency: Frequency
    price_basis: PriceBasis


def normalize_ticker(ticker: str) -> str:
    """Strip whitespace and uppercase a user-provided ticker symbol."""
    cleaned = ticker.strip().upper()
    if not cleaned:
        raise ValueError("Ticker symbol cannot be empty.")
    return cleaned


def get_periods_per_year(
    frequency: Frequency,
    *,
    use_365_days: bool = False,
) -> int:
    """Return annualization factor for the given frequency."""
    if frequency not in PERIODS_PER_YEAR:
        raise ValueError(f"Unsupported frequency: {frequency!r}.")
    if frequency == "D" and use_365_days:
        return 365
    return PERIODS_PER_YEAR[frequency]


def _normalize_date_index(index: pd.Index) -> pd.DatetimeIndex:
    """Return a sorted, timezone-naive DatetimeIndex named 'Date'."""
    dt_index = pd.DatetimeIndex(pd.to_datetime(index))
    if dt_index.tz is not None:
        dt_index = dt_index.tz_localize(None)
    dt_index.name = "Date"
    return dt_index


def extract_price_series(
    raw_df: pd.DataFrame,
    ticker: str,
    price_basis: PriceBasis = "Adj Close",
) -> pd.Series:
    """Extract a clean float price Series from a yfinance download frame.

    Handles both flat single-ticker columns and MultiIndex columns returned
    by newer versions of yfinance. Falls back to 'Close' only if 'Adj Close'
    is unavailable.
    """
    if raw_df.empty:
        raise ValueError(f"No historical price data returned for '{ticker}'.")

    if isinstance(raw_df.columns, pd.MultiIndex):
        level_0 = raw_df.columns.get_level_values(0)
        level_1 = raw_df.columns.get_level_values(1)
        if price_basis in level_0:
            selected = raw_df[price_basis]
        elif price_basis == "Adj Close" and "Close" in level_0:
            selected = raw_df["Close"]
        elif price_basis in level_1:
            selected = raw_df.xs(price_basis, axis=1, level=1)
        elif price_basis == "Adj Close" and "Close" in level_1:
            selected = raw_df.xs("Close", axis=1, level=1)
        else:
            raise ValueError(
                f"Neither '{price_basis}' nor 'Close' found for '{ticker}'."
            )

        if isinstance(selected, pd.DataFrame):
            if ticker in selected.columns:
                series = selected[ticker]
            elif selected.shape[1] == 1:
                series = selected.iloc[:, 0]
            else:
                raise ValueError(
                    f"Unable to locate column for '{ticker}' in downloaded data."
                )
        else:
            series = selected
    else:
        if price_basis in raw_df.columns:
            raw_col = raw_df[price_basis]
        elif price_basis == "Adj Close" and "Close" in raw_df.columns:
            raw_col = raw_df["Close"]
        else:
            raise ValueError(
                f"Neither '{price_basis}' nor 'Close' found for '{ticker}'."
            )
        if isinstance(raw_col, pd.DataFrame):
            series = cast(pd.DataFrame, raw_col).iloc[:, 0]
        else:
            series = raw_col

    numeric_values = pd.Series(
        pd.to_numeric(series, errors="coerce"), dtype="float64"
    ).to_numpy(dtype=np.float64)
    numeric = pd.Series(
        numeric_values,
        index=_normalize_date_index(series.index),
        name=ticker,
        dtype="float64",
    )
    cleaned = numeric.dropna().sort_index()
    cleaned = cast(pd.Series, cleaned.loc[~cleaned.index.duplicated(keep="last")])
    if cleaned.empty:
        raise ValueError(f"All price observations for '{ticker}' are missing.")
    return cleaned


def resample_prices(prices: pd.Series, frequency: Frequency) -> pd.Series:
    """Resample a Date-indexed price Series to D, W-FRI, or ME closing prices."""
    if frequency not in PERIODS_PER_YEAR:
        raise ValueError(f"Unsupported frequency: {frequency!r}.")

    working = prices.copy()
    working.index = _normalize_date_index(working.index)
    working = working.dropna().sort_index()
    if working.empty:
        raise ValueError("Price series is empty after dropping missing values.")

    if frequency == "D":
        resampled = working
    else:
        rule = _RESAMPLE_RULES[frequency]
        resampled = working.resample(rule).last().dropna()

    resampled.index.name = "Date"
    resampled.name = prices.name
    return resampled


def compute_log_returns(prices: pd.Series, ticker: str) -> pd.DataFrame:
    """Compute decimal period log returns in a standardized (Date, ticker) frame.

    Requires at least 3 price observations (>= 2 log returns) and strictly
    positive prices.
    """
    cleaned = prices.dropna().sort_index()
    if len(cleaned) < 3:
        raise ValueError(
            f"At least 3 price observations are required for '{ticker}' "
            f"(got {len(cleaned)})."
        )
    if bool((cleaned <= 0).any()):
        raise ValueError(
            f"Prices for '{ticker}' must be strictly positive to compute log returns."
        )

    values = np.log(cleaned.to_numpy(dtype=np.float64))
    log_rets = np.diff(values)
    result = pd.DataFrame(
        {ticker: log_rets},
        index=_normalize_date_index(cleaned.index[1:]),
        dtype="float64",
    )
    return result


def fetch_currency(ticker: str) -> str | None:
    """Best-effort lookup of ISO currency code via yfinance Ticker.info."""
    try:
        info = yf.Ticker(ticker).info
        raw_currency = cast(object, info.get("currency"))
        if isinstance(raw_currency, str) and raw_currency.strip():
            return raw_currency.strip().upper()
    except Exception:
        return None
    return None


def load_asset_data(
    ticker: str,
    start_date: date,
    end_date: date,
    *,
    frequency: Frequency = "D",
    price_basis: PriceBasis = "Adj Close",
    use_365_days: bool = False,
) -> AssetData:
    """Fetch, clean, resample, and return standardized price and log-return data."""
    symbol = normalize_ticker(ticker)
    if start_date >= end_date:
        raise ValueError("Start date must be strictly earlier than end date.")
    periods_per_year = get_periods_per_year(frequency, use_365_days=use_365_days)

    raw_df = yf.download(
        tickers=symbol,
        start=start_date.isoformat(),
        end=end_date.isoformat(),
        auto_adjust=False,
        progress=False,
    )
    if raw_df is None or raw_df.empty:
        raise ValueError(
            f"No data found for ticker '{symbol}' between "
            f"{start_date.isoformat()} and {end_date.isoformat()}."
        )

    raw_series = extract_price_series(raw_df, symbol, price_basis=price_basis)
    resampled = resample_prices(raw_series, frequency=frequency)
    log_returns = compute_log_returns(resampled, ticker=symbol)
    prices_df = pd.DataFrame(
        {symbol: resampled.to_numpy(dtype=np.float64)},
        index=_normalize_date_index(resampled.index),
        dtype="float64",
    )
    spot_price = float(resampled.iloc[-1])
    currency = fetch_currency(symbol)

    return AssetData(
        ticker=symbol,
        prices=prices_df,
        log_returns=log_returns,
        spot_price=spot_price,
        currency=currency,
        periods_per_year=periods_per_year,
        frequency=frequency,
        price_basis=price_basis,
    )
