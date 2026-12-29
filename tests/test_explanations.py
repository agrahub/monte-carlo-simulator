"""Unit tests for monte_carlo_simulator.explanations."""

from __future__ import annotations

import numpy as np

from monte_carlo_simulator.explanations import (
    CHART_GUIDES,
    GLOSSARY_ITEMS,
    KPI_TOOLTIPS,
    LIMITATION_BULLETS,
    MODEL_DESCRIPTIONS,
    MODEL_LABELS,
    SIDEBAR_TOOLTIPS,
    describe_parameter_mode_note,
    format_value,
    summarize_outcome_caption,
    summarize_skew_caption,
)
from monte_carlo_simulator.metrics import summarize_simulation


def test_copy_dictionaries_cover_all_models_and_core_items() -> None:
    expected_models = {"gbm", "bootstrap", "student_t"}
    assert set(MODEL_LABELS.keys()) == expected_models
    assert set(MODEL_DESCRIPTIONS.keys()) == expected_models
    assert "ticker" in SIDEBAR_TOOLTIPS
    assert "median_terminal" in KPI_TOOLTIPS
    assert {"fan_chart", "histogram"}.issubset(CHART_GUIDES.keys())
    assert len(GLOSSARY_ITEMS) >= 5
    assert any("investment advice" in item.lower() for item in LIMITATION_BULLETS)


def test_format_value_with_and_without_currency() -> None:
    assert format_value(10_500.4, "idr") == "IDR 10,500"
    assert format_value(10_500.4, None) == "10,500"
    assert format_value(10_500.4, "   ") == "10,500"


def test_describe_parameter_mode_note_branches() -> None:
    assert "disabled" in describe_parameter_mode_note("bootstrap", "manual").lower()
    assert "manual override" in describe_parameter_mode_note("gbm", "manual").lower()
    assert "auto-estimate" in describe_parameter_mode_note("student_t", "auto").lower()


def test_summarize_skew_caption_detects_skew_and_alignment() -> None:
    skewed = summarize_skew_caption(12_000.0, 10_500.0, 10_000.0, "USD")
    assert "positively skewed" in skewed
    assert "median" in skewed.lower()

    aligned = summarize_skew_caption(10_050.0, 10_000.0, 10_000.0, None)
    assert "closely aligned" in aligned


def test_summarize_outcome_caption_with_and_without_target() -> None:
    paths = np.array(
        [
            [100.0, 100.0, 100.0, 100.0],
            [110.0, 90.0, 120.0, 80.0],
        ],
        dtype=np.float64,
    )
    summary_with_target = summarize_simulation(
        paths,
        spot_price=100.0,
        initial_investment=10_000.0,
        target_value=11_500.0,
    )
    caption = summarize_outcome_caption(
        "^JKSE", "gbm", summary_with_target, currency="IDR"
    )
    assert "^JKSE" in caption
    assert "Geometric Brownian Motion" in caption
    assert "IDR" in caption
    assert "target" in caption.lower()

    summary_no_target = summarize_simulation(
        paths,
        spot_price=100.0,
        initial_investment=10_000.0,
        target_value=None,
    )
    caption_no_target = summarize_outcome_caption(
        "^JKSE", "student_t", summary_no_target
    )
    assert "target" not in caption_no_target.lower()
