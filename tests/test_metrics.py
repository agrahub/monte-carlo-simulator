"""Unit tests for monte_carlo_simulator.metrics."""

from __future__ import annotations

import numpy as np
import pytest

from monte_carlo_simulator.metrics import (
    SimulationSummary,
    compute_horizon_var_cvar,
    compute_path_max_drawdowns,
    compute_percentile_bands,
    scale_paths_to_value,
    summarize_simulation,
)


def test_scale_paths_to_value_matches_reference() -> None:
    price_paths = np.array(
        [
            [100.0, 100.0],
            [110.0, 90.0],
            [120.0, 80.0],
        ],
        dtype=np.float64,
    )
    scaled = scale_paths_to_value(price_paths, spot_price=100.0, initial_investment=500)
    expected = np.array(
        [
            [500.0, 500.0],
            [550.0, 450.0],
            [600.0, 400.0],
        ],
        dtype=np.float64,
    )
    np.testing.assert_allclose(scaled, expected, atol=1e-9)


def test_scale_paths_to_value_validates_inputs() -> None:
    valid = np.ones((2, 2), dtype=np.float64)
    with pytest.raises(ValueError, match="spot_price"):
        scale_paths_to_value(valid, spot_price=0.0, initial_investment=100.0)
    with pytest.raises(ValueError, match="initial_investment"):
        scale_paths_to_value(valid, spot_price=10.0, initial_investment=-5.0)
    with pytest.raises(ValueError, match="2D array"):
        scale_paths_to_value(np.array([1.0, 2.0]), spot_price=1.0, initial_investment=1)
    bad = np.array([[1.0, np.nan], [1.0, 1.0]])
    with pytest.raises(ValueError, match="finite"):
        scale_paths_to_value(bad, spot_price=1.0, initial_investment=1.0)


def test_compute_percentile_bands_matches_numpy() -> None:
    paths = np.vstack([np.full(101, 100.0), np.linspace(0.0, 100.0, 101)])
    bands = compute_percentile_bands(paths)
    assert bands.p5[-1] == pytest.approx(5.0, abs=1e-9)
    assert bands.p25[-1] == pytest.approx(25.0, abs=1e-9)
    assert bands.p50[-1] == pytest.approx(50.0, abs=1e-9)
    assert bands.p75[-1] == pytest.approx(75.0, abs=1e-9)
    assert bands.p95[-1] == pytest.approx(95.0, abs=1e-9)


def test_compute_path_max_drawdowns_exact() -> None:
    paths = np.array(
        [
            [100.0, 100.0],
            [120.0, 110.0],
            [90.0, 121.0],
            [110.0, 121.0],
        ],
        dtype=np.float64,
    )
    dds = compute_path_max_drawdowns(paths)
    # Path 0: peak 120 -> trough 90 => 30/120 = 0.25. Path 1: never drops => 0.0.
    np.testing.assert_allclose(dds, [0.25, 0.0], atol=1e-9)


def test_compute_path_max_drawdowns_rejects_non_positive() -> None:
    paths = np.array([[100.0], [0.0]], dtype=np.float64)
    with pytest.raises(ValueError, match="strictly positive"):
        compute_path_max_drawdowns(paths)


@pytest.mark.parametrize("confidence", [0.90, 0.95, 0.99])
def test_compute_horizon_var_cvar_properties(confidence: float) -> None:
    terminals = np.linspace(50.0, 150.0, 101)
    var_amt, var_pct, cvar_amt, cvar_pct = compute_horizon_var_cvar(
        terminals, initial_investment=100.0, confidence_level=confidence
    )
    assert cvar_amt >= var_amt
    assert var_pct == pytest.approx(var_amt / 100.0, rel=1e-9)
    assert cvar_pct == pytest.approx(cvar_amt / 100.0, rel=1e-9)


def test_compute_horizon_var_cvar_exact_95() -> None:
    # Losses are [0, 10, 20, ..., 100] when initial = 100, terminals = [100, 90, ..., 0]
    terminals = np.linspace(100.0, 0.0, 101)
    var_amt, var_pct, cvar_amt, cvar_pct = compute_horizon_var_cvar(
        terminals, initial_investment=100.0, confidence_level=0.95
    )
    assert var_amt == pytest.approx(95.0, abs=1e-9)
    assert var_pct == pytest.approx(0.95, abs=1e-9)
    # Tail losses >= 95 are [95, 96, 97, 98, 99, 100], mean = 97.5
    assert cvar_amt == pytest.approx(97.5, abs=1e-9)
    assert cvar_pct == pytest.approx(0.975, abs=1e-9)


def test_compute_horizon_var_cvar_validates_inputs() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        compute_horizon_var_cvar(np.array([100.0]), 100.0, confidence_level=1.0)
    with pytest.raises(ValueError, match="non-empty 1D"):
        compute_horizon_var_cvar(np.array([]), 100.0, confidence_level=0.95)
    with pytest.raises(ValueError, match="finite"):
        compute_horizon_var_cvar(
            np.array([100.0, np.inf]), 100.0, confidence_level=0.95
        )


def test_summarize_simulation_end_to_end() -> None:
    price_paths = np.array(
        [
            [50.0, 50.0, 50.0, 50.0],
            [55.0, 45.0, 60.0, 40.0],
            [60.0, 50.0, 75.0, 35.0],
        ],
        dtype=np.float64,
    )
    summary = summarize_simulation(
        price_paths,
        spot_price=50.0,
        initial_investment=100.0,
        target_value=140.0,
        confidence_level=0.95,
    )
    assert isinstance(summary, SimulationSummary)
    # Terminals in value: [120, 100, 150, 70]
    assert summary.mean_terminal == pytest.approx(110.0, abs=1e-9)
    assert summary.median_terminal == pytest.approx(110.0, abs=1e-9)
    assert summary.prob_profit == pytest.approx(0.5, abs=1e-9)
    assert summary.prob_target == pytest.approx(0.25, abs=1e-9)
    assert summary.cvar_amount >= summary.var_amount

    no_target = summarize_simulation(price_paths, spot_price=50.0)
    assert no_target.prob_target is None


def test_summarize_simulation_rejects_bad_target() -> None:
    price_paths = np.array([[50.0], [55.0]], dtype=np.float64)
    with pytest.raises(ValueError, match="target_value"):
        summarize_simulation(price_paths, spot_price=50.0, target_value=-10.0)
