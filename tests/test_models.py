"""Unit tests for monte_carlo_simulator.models."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from monte_carlo_simulator.models import (
    DEFAULT_FALLBACK_DF,
    MAX_PATHS,
    MIN_STUDENT_T_DF,
    SimulationResult,
    estimate_parameters,
    resolve_parameters,
    simulate_paths,
)


def _sample_returns(n: int = 500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rets = rng.normal(loc=0.0004, scale=0.015, size=n)
    idx = pd.date_range("2023-01-01", periods=n, freq="B", name="Date")
    return pd.DataFrame({"^JKSE": rets}, index=idx)


def test_estimate_parameters_matches_reference() -> None:
    df = _sample_returns()
    arr = df["^JKSE"].to_numpy()
    params = estimate_parameters(df, periods_per_year=252)

    expected_sigma = float(np.std(arr, ddof=1)) * math.sqrt(252)
    expected_log_mean = float(np.mean(arr)) * 252
    expected_mu = expected_log_mean + 0.5 * expected_sigma**2

    assert params.sigma == pytest.approx(expected_sigma, rel=1e-9)
    assert params.log_mean_annual == pytest.approx(expected_log_mean, rel=1e-9)
    assert params.mu == pytest.approx(expected_mu, rel=1e-9)
    assert params.df_t >= MIN_STUDENT_T_DF


def test_estimate_parameters_constant_returns_uses_fallback_df() -> None:
    rets = pd.Series([0.001] * 20, name="FLAT")
    params = estimate_parameters(rets, periods_per_year=252)
    assert params.sigma == pytest.approx(0.0, abs=1e-12)
    assert params.df_t == pytest.approx(DEFAULT_FALLBACK_DF)


def test_estimate_parameters_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        estimate_parameters(_sample_returns(), periods_per_year=0)

    two_col = pd.DataFrame({"A": [0.01, 0.02], "B": [0.01, -0.01]})
    with pytest.raises(ValueError, match="exactly 1 column"):
        estimate_parameters(two_col, periods_per_year=252)

    with pytest.raises(ValueError, match="At least 2"):
        estimate_parameters(pd.Series([0.01]), periods_per_year=252)


def test_resolve_parameters_manual_override_and_bootstrap_ignores_override() -> None:
    df = _sample_returns()
    auto = estimate_parameters(df, 252)

    manual = resolve_parameters(
        df,
        252,
        model="student_t",
        parameter_mode="manual",
        manual_mu=0.12,
        manual_sigma=0.25,
        manual_df_t=6.0,
    )
    assert manual.mu == pytest.approx(0.12)
    assert manual.sigma == pytest.approx(0.25)
    assert manual.df_t == pytest.approx(6.0)
    assert manual.log_mean_annual == pytest.approx(0.12 - 0.5 * 0.25**2)

    bootstrap = resolve_parameters(
        df,
        252,
        model="bootstrap",
        parameter_mode="manual",
        manual_mu=0.99,
        manual_sigma=0.99,
    )
    assert bootstrap == auto


def test_resolve_parameters_rejects_invalid_overrides() -> None:
    df = _sample_returns()
    with pytest.raises(ValueError, match=">= 0"):
        resolve_parameters(df, 252, parameter_mode="manual", manual_sigma=-0.1)
    with pytest.raises(ValueError, match=">= 3.0"):
        resolve_parameters(
            df, 252, model="student_t", parameter_mode="manual", manual_df_t=2.0
        )


@pytest.mark.parametrize("model", ["gbm", "bootstrap", "student_t"])
def test_simulate_paths_reproducible_with_fixed_seed(model: str) -> None:
    df = _sample_returns()
    r1 = simulate_paths(
        7000.0,
        df,
        horizon_steps=20,
        n_paths=50,
        model=model,  # type: ignore[arg-type]
        seed=123,
    )
    r2 = simulate_paths(
        7000.0,
        df,
        horizon_steps=20,
        n_paths=50,
        model=model,  # type: ignore[arg-type]
        seed=123,
    )
    assert isinstance(r1, SimulationResult)
    assert r1.paths.shape == (21, 50)
    np.testing.assert_allclose(r1.paths[0, :], 7000.0)
    np.testing.assert_array_equal(r1.paths, r2.paths)


def test_simulate_paths_gbm_moment_convergence() -> None:
    df = _sample_returns()
    mu, sigma = 0.08, 0.20
    res = simulate_paths(
        100.0,
        df,
        horizon_steps=252,
        n_paths=10_000,
        periods_per_year=252,
        model="gbm",
        parameter_mode="manual",
        manual_mu=mu,
        manual_sigma=sigma,
        seed=7,
    )
    terminal_log_rets = np.log(res.paths[-1, :] / 100.0)
    expected_mean = mu - 0.5 * sigma**2
    assert float(np.mean(terminal_log_rets)) == pytest.approx(expected_mean, abs=0.015)
    assert float(np.std(terminal_log_rets, ddof=1)) == pytest.approx(sigma, abs=0.015)


def test_simulate_paths_student_t_variance_scaling() -> None:
    df = _sample_returns()
    mu, sigma = 0.05, 0.20
    res = simulate_paths(
        100.0,
        df,
        horizon_steps=252,
        n_paths=10_000,
        periods_per_year=252,
        model="student_t",
        parameter_mode="manual",
        manual_mu=mu,
        manual_sigma=sigma,
        manual_df_t=5.0,
        seed=11,
    )
    terminal_log_rets = np.log(res.paths[-1, :] / 100.0)
    assert float(np.std(terminal_log_rets, ddof=1)) == pytest.approx(sigma, abs=0.02)


def test_simulate_paths_zero_volatility_is_deterministic() -> None:
    df = _sample_returns()
    mu = 0.10
    res = simulate_paths(
        100.0,
        df,
        horizon_steps=252,
        n_paths=10,
        periods_per_year=252,
        model="gbm",
        parameter_mode="manual",
        manual_mu=mu,
        manual_sigma=0.0,
        seed=1,
    )
    expected_terminal = 100.0 * math.exp(mu)
    np.testing.assert_allclose(res.paths[-1, :], expected_terminal, rtol=1e-9)


def test_simulate_paths_validates_bounds() -> None:
    df = _sample_returns()
    with pytest.raises(ValueError, match="strictly positive"):
        simulate_paths(0.0, df, horizon_steps=10)
    with pytest.raises(ValueError, match="at least 1"):
        simulate_paths(100.0, df, horizon_steps=0)
    with pytest.raises(ValueError, match=f"between 1 and {MAX_PATHS}"):
        simulate_paths(100.0, df, horizon_steps=10, n_paths=MAX_PATHS + 1)
