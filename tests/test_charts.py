"""Unit tests for monte_carlo_simulator.charts."""

from __future__ import annotations

import numpy as np
import pytest

from monte_carlo_simulator.charts import (
    MAX_SAMPLE_PATHS,
    build_fan_chart,
    build_terminal_histogram,
)
from monte_carlo_simulator.metrics import summarize_simulation


def _make_summary(target_value: float | None = 11_500.0):
    rng = np.random.default_rng(0)
    steps = rng.normal(0.0005, 0.015, size=(30, 200))
    paths = np.vstack([np.full(200, 100.0), 100.0 * np.exp(np.cumsum(steps, axis=0))])
    return summarize_simulation(
        paths,
        spot_price=100.0,
        initial_investment=10_000.0,
        target_value=target_value,
        confidence_level=0.95,
    )


def test_build_fan_chart_returns_figure_with_expected_traces() -> None:
    summary = _make_summary()
    fig = build_fan_chart(
        summary,
        ticker="^JKSE",
        model_label="GBM",
        step_label="Day",
        currency="IDR",
        n_sample_paths=10,
    )
    assert isinstance(fig.data, (list, tuple))
    assert len(fig.data) == 15
    # 4 band traces + 10 sample paths + 1 median line = 15 traces
    assert len(fig.data) == 15
    title_text = fig.layout.title.text  # type: ignore[union-attr]
    assert "^JKSE" in str(title_text)
    assert len(fig.layout.annotations) >= 2  # start + target lines


def test_build_fan_chart_validates_sample_path_cap() -> None:
    summary = _make_summary(target_value=None)
    with pytest.raises(ValueError, match=f"between 0 and {MAX_SAMPLE_PATHS}"):
        build_fan_chart(
            summary,
            ticker="^JKSE",
            model_label="GBM",
            n_sample_paths=MAX_SAMPLE_PATHS + 1,
        )


def test_build_terminal_histogram_uses_neutral_annotation_bg() -> None:
    summary = _make_summary(target_value=12_000.0)
    fig = build_terminal_histogram(
        summary,
        ticker="^JKSE",
        model_label="GBM",
        currency="IDR",
        nbins=30,
    )
    assert isinstance(fig.data, (list, tuple))
    assert len(fig.data) == 1
    assert len(fig.data) == 1
    assert len(fig.layout.annotations) == 5  # start, median, mean, VaR, target
    for ann in fig.layout.annotations:
        assert ann.bgcolor == "rgba(128, 128, 128, 0.12)"


def test_build_terminal_histogram_rejects_tiny_nbins() -> None:
    summary = _make_summary()
    with pytest.raises(ValueError, match="at least 5"):
        build_terminal_histogram(summary, ticker="^JKSE", model_label="GBM", nbins=2)
