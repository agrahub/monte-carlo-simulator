"""Unit tests for monte_carlo_simulator.data (zero live network calls)."""

from __future__ import annotations

from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import pytest

from monte_carlo_simulator.data import (
    AssetData,
    compute_log_returns,
    extract_price_series,
    fetch_currency,
    get_periods_per_year,
    load_asset_data,
    normalize_ticker,
    resample_prices,
)


def _make_price_df(
    dates: pd.DatetimeIndex,
    close: list[float],
    adj_close: list[float] | None = None,
    *,
    multiindex: bool = False,
    ticker: str = "^JKSE",
) -> pd.DataFrame:
    data: dict[str, list[float]] = {"Close": close}
    if adj_close is not None:
        data["Adj Close"] = adj_close
    df = pd.DataFrame(data, index=dates)
    if multiindex:
        df.columns = pd.MultiIndex.from_product([df.columns, [ticker]])
    return df


def test_normalize_ticker_trims_and_uppercases() -> None:
    assert normalize_ticker("  bbca.jk ") == "BBCA.JK"


def test_normalize_ticker_empty_raises() -> None:
    with pytest.raises(ValueError, match="empty"):
        normalize_ticker("   ")


def test_get_periods_per_year_defaults_and_crypto_toggle() -> None:
    assert get_periods_per_year("D") == 252
    assert get_periods_per_year("W") == 52
    assert get_periods_per_year("M") == 12
    assert get_periods_per_year("D", use_365_days=True) == 365
    assert get_periods_per_year("W", use_365_days=True) == 52


def test_extract_price_series_flat_and_multiindex() -> None:
    dates = pd.date_range("2025-01-01", periods=3, freq="B", tz="UTC")
    flat = _make_price_df(dates, [100.0, 102.0, 101.0], [99.0, 101.0, 100.0])
    s_flat = extract_price_series(flat, "TEST", "Adj Close")
    assert s_flat.index.name == "Date"
    assert s_flat.index.tz is None  # type: ignore[attr-defined]
    np.testing.assert_allclose(s_flat.to_numpy(), [99.0, 101.0, 100.0], atol=1e-9)

    mi = _make_price_df(
        dates,
        [100.0, 102.0, 101.0],
        [98.0, 100.0, 99.0],
        multiindex=True,
        ticker="^JKSE",
    )
    s_mi = extract_price_series(mi, "^JKSE", "Adj Close")
    np.testing.assert_allclose(s_mi.to_numpy(), [98.0, 100.0, 99.0], atol=1e-9)


def test_extract_price_series_falls_back_to_close_when_adj_missing() -> None:
    dates = pd.date_range("2025-01-01", periods=3, freq="B")
    df = _make_price_df(dates, [10.0, 11.0, 12.0], adj_close=None)
    result = extract_price_series(df, "TEST", "Adj Close")
    np.testing.assert_allclose(result.to_numpy(), [10.0, 11.0, 12.0], atol=1e-9)


def test_extract_price_series_invalid_frames_raise() -> None:
    with pytest.raises(ValueError, match="No historical price data"):
        extract_price_series(pd.DataFrame(), "TEST")

    dates = pd.date_range("2025-01-01", periods=2, freq="B")
    bad = pd.DataFrame({"Open": [1.0, 2.0]}, index=dates)
    with pytest.raises(ValueError, match="Neither"):
        extract_price_series(bad, "TEST")


def test_resample_prices_daily_weekly_monthly() -> None:
    dates = pd.date_range("2025-01-01", periods=40, freq="B")
    series = pd.Series(np.arange(100.0, 140.0), index=dates, name="TEST")

    daily = resample_prices(series, "D")
    weekly = resample_prices(series, "W")
    monthly = resample_prices(series, "M")

    assert len(daily) == 40
    assert len(weekly) < len(daily)
    assert len(monthly) == 2
    assert weekly.index.name == "Date"
    assert monthly.index.name == "Date"


def test_compute_log_returns_matches_reference() -> None:
    dates = pd.date_range("2025-01-01", periods=4, freq="B")
    prices = pd.Series([100.0, 110.0, 99.0, 108.9], index=dates, name="TEST")
    result = compute_log_returns(prices, "TEST")

    expected = np.log([110.0 / 100.0, 99.0 / 110.0, 108.9 / 99.0])
    assert result.index.name == "Date"
    assert list(result.columns) == ["TEST"]
    np.testing.assert_allclose(result["TEST"].to_numpy(), expected, atol=1e-9)


def test_compute_log_returns_validates_length_and_positivity() -> None:
    dates = pd.date_range("2025-01-01", periods=2, freq="B")
    with pytest.raises(ValueError, match="At least 3"):
        compute_log_returns(pd.Series([100.0, 101.0], index=dates), "TEST")

    dates3 = pd.date_range("2025-01-01", periods=3, freq="B")
    with pytest.raises(ValueError, match="strictly positive"):
        compute_log_returns(pd.Series([100.0, 0.0, 101.0], index=dates3), "TEST")


def test_fetch_currency_handles_success_and_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeTicker:
        def __init__(self, symbol: str) -> None:
            self.info = {"currency": "idr"}

    monkeypatch.setattr("monte_carlo_simulator.data.yf.Ticker", _FakeTicker)
    assert fetch_currency("^JKSE") == "IDR"

    class _BrokenTicker:
        def __init__(self, symbol: str) -> None:
            raise RuntimeError("network error")

    monkeypatch.setattr("monte_carlo_simulator.data.yf.Ticker", _BrokenTicker)
    assert fetch_currency("^JKSE") is None


def test_load_asset_data_mocked_yfinance(monkeypatch: pytest.MonkeyPatch) -> None:
    dates = pd.date_range("2025-01-01", periods=5, freq="B")
    fake_df = _make_price_df(
        dates,
        [7000.0, 7050.0, 7025.0, 7100.0, 7150.0],
        [7000.0, 7050.0, 7025.0, 7100.0, 7150.0],
        multiindex=True,
        ticker="^JKSE",
    )

    def _fake_download(**kwargs: Any) -> pd.DataFrame:
        return fake_df

    class _FakeTicker:
        def __init__(self, symbol: str) -> None:
            self.info = {"currency": "IDR"}

    monkeypatch.setattr("monte_carlo_simulator.data.yf.download", _fake_download)
    monkeypatch.setattr("monte_carlo_simulator.data.yf.Ticker", _FakeTicker)

    asset = load_asset_data(
        "^jkse",
        date(2025, 1, 1),
        date(2025, 1, 10),
        frequency="D",
        price_basis="Adj Close",
    )
    assert isinstance(asset, AssetData)
    assert asset.ticker == "^JKSE"
    assert asset.currency == "IDR"
    assert asset.spot_price == pytest.approx(7150.0)
    assert len(asset.log_returns) == 4
    assert asset.periods_per_year == 252


def test_load_asset_data_invalid_dates_and_empty_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValueError, match="strictly earlier"):
        load_asset_data("^JKSE", date(2025, 5, 1), date(2025, 5, 1))

    def _empty_download(**kwargs: Any) -> pd.DataFrame:
        return pd.DataFrame()

    monkeypatch.setattr("monte_carlo_simulator.data.yf.download", _empty_download)
    with pytest.raises(ValueError, match="No data found"):
        load_asset_data("^BAD", date(2025, 1, 1), date(2025, 2, 1))
